# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Inkpress — Production Web Application and REST API Server.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Dict, Any

from flask import (
    Flask, render_template, request, jsonify,
    send_file, abort, redirect, url_for, Response
)
from playwright.async_api import async_playwright

from inkpress.parsers import MarkdownPipeline
from inkpress.converter import (
    CLIENT_RENDER_BOOTSTRAP,
    secure_route_interceptor,
)
from inkpress.images import (
    prepare_image,
    convert_images_to_pdf_bytes,
    extract_pdf_to_images,
)
from inkpress.mermaid import (
    render_mermaid_async,
    extract_and_render_markdown_zip,
)
from inkpress.video import (
    VideoConfig,
    MermaidVideoRenderer,
)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

app = Flask(
    __name__,
    static_folder=str(STATIC_DIR),
    template_folder=str(TEMPLATES_DIR),
)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB max
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0
app.config["TEMPLATES_AUTO_RELOAD"] = True
app.jinja_env.auto_reload = True


@dataclass
class StoredDownload:
    data: bytes
    filename: str
    mimetype: str
    created_at: float
    ttl_seconds: float = 600.0  # 10 minutes


class BoundedDownloadStore:
    def __init__(self, max_items: int = 300) -> None:
        self.max_items = max_items
        self._store: Dict[str, StoredDownload] = {}

    def put(self, token: str, item: StoredDownload) -> None:
        self._evict_expired()
        if len(self._store) >= self.max_items:
            oldest = min(self._store.keys(), key=lambda k: self._store[k].created_at)
            self._store.pop(oldest, None)
        self._store[token] = item

    def get_and_remove(self, token: str) -> Optional[StoredDownload]:
        self._evict_expired()
        return self._store.pop(token, None)

    def _evict_expired(self) -> None:
        now = time.time()
        expired = [k for k, v in self._store.items() if (now - v.created_at) > v.ttl_seconds]
        for k in expired:
            self._store.pop(k, None)


downloads_store = BoundedDownloadStore()
video_jobs: Dict[str, Dict[str, Any]] = {}


def sanitize_filename(name: Optional[str], default: str, ext: str) -> str:
    """Clean a user-provided filename and ensure correct extension."""
    if not name:
        return default
    cleaned = re.sub(r'[\r\n\x00<>/\\|?*":]', '', name.strip())
    cleaned = cleaned.strip('. ')
    if not cleaned:
        return default
    if not cleaned.lower().endswith(ext.lower()):
        cleaned += ext
    return cleaned


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.route("/api/download/<token>")
def serve_download(token: str):
    """Serve generated file via GET with token verification."""
    item = downloads_store.get_and_remove(token)
    if not item:
        abort(404)

    return send_file(
        io.BytesIO(item.data),
        mimetype=item.mimetype,
        as_attachment=True,
        download_name=item.filename,
    )


@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/md")
def md_tool():
    return render_template("md.html")


@app.route("/preview", methods=["POST"])
def preview():
    data = request.get_json(silent=True) or {}
    md_text = data.get("markdown", "")
    theme = data.get("theme", "black").lower()
    if theme not in ("black", "white"):
        theme = "black"

    html = MarkdownPipeline.convert(md_text, theme=theme)
    return jsonify({"html": html})


@app.route("/download", methods=["POST"])
def download():
    """Convert Markdown to PDF and return tokenized redirect."""
    if request.content_type and "application/json" in request.content_type:
        data = request.get_json(silent=True) or {}
        md_text = data.get("markdown", "")
        custom_name = data.get("filename", "")
        theme = data.get("theme", "black").lower()
    else:
        md_text = request.form.get("markdown", "")
        custom_name = request.form.get("filename", "")
        theme = request.form.get("theme", "black").lower()

    if theme not in ("black", "white"):
        theme = "black"

    filename = sanitize_filename(custom_name, "inkpress-export.pdf", ".pdf")

    css_file = STATIC_DIR / ("pdf-white.css" if theme == "white" else "pdf.css")
    css_text = css_file.read_text(encoding="utf-8") if css_file.exists() else ""
    body = MarkdownPipeline.convert(md_text, theme=theme)
    mermaid_theme = "default" if theme == "white" else "dark"

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/contrib/auto-render.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
<style>{css_text}</style>
</head>
<body>
{body}
{CLIENT_RENDER_BOOTSTRAP.replace('__MERMAID_THEME__', mermaid_theme)}
</body>
</html>"""

    async def _render():
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
            context = await browser.new_context()
            page = await context.new_page()
            await page.route("**/*", secure_route_interceptor)
            await page.set_content(full_html, wait_until="networkidle", timeout=25000)
            try:
                await page.wait_for_function(
                    "window.__inkpressRenderReady === true && "
                    "(window.__inkpressMermaidExpected || 0) <= (window.__inkpressMermaidRendered || 0)",
                    timeout=15000,
                )
            except Exception:
                await page.wait_for_timeout(1000)

            pdf_bytes = await page.pdf(
                format="A4",
                print_background=True,
                margin={"top": "15mm", "bottom": "15mm", "left": "15mm", "right": "15mm"},
                display_header_footer=True,
                header_template='<span></span>',
                footer_template=(
                    '<div style="width:100%;text-align:center;font-size:8pt;color:#666;font-family:Inter,sans-serif;">'
                    '<span class="pageNumber"></span> / <span class="totalPages"></span>'
                    '</div>'
                ),
            )
            await context.close()
            await browser.close()
            return pdf_bytes

    pdf_bytes = asyncio.run(_render())
    token = str(uuid.uuid4())
    downloads_store.put(
        token,
        StoredDownload(
            data=pdf_bytes,
            filename=filename,
            mimetype="application/pdf",
            created_at=time.time(),
        )
    )
    return redirect(url_for("serve_download", token=token), code=303)


# ── Mermaid → Image & Studio ──────────────────────────────────────────

@app.route("/mermaid2img")
def mermaid2img_tool():
    return render_template("mermaid2img.html")


@app.route("/api/mermaid2img", methods=["POST"])
def api_mermaid2img():
    """Render single Mermaid diagram to PNG, SVG, PDF, or WebP with unlimited text."""
    if request.content_type and "application/json" in request.content_type:
        data = request.get_json(silent=True) or {}
    else:
        data = request.form

    diagram = data.get("diagram") or data.get("mermaid") or data.get("code") or ""
    if not diagram.strip():
        return jsonify({"error": "No Mermaid source provided", "success": False}), 400

    fmt = str(data.get("format", "png")).lower().strip(".")
    if fmt not in ("png", "svg", "pdf", "webp", "jpeg", "jpg"):
        fmt = "png"

    quality = str(data.get("quality", "8k")).lower().strip()
    theme = str(data.get("theme", "oled_pitch_black")).lower().strip()
    custom_name = data.get("filename", "")
    scale_raw = data.get("scale")
    scale = float(scale_raw) if scale_raw is not None and str(scale_raw).replace(".", "", 1).isdigit() else None
    background = data.get("background") or data.get("bg")
    custom_css = data.get("custom_css")
    padding = int(data.get("padding", 32))
    response_type = str(data.get("response_type", "json")).lower()

    ext = f".{fmt}"
    filename = sanitize_filename(custom_name, f"mermaid-diagram{ext}", ext)

    try:
        img_bytes, mimetype = asyncio.run(
            render_mermaid_async(
                source=diagram,
                fmt=fmt,
                quality=quality,
                theme=theme,
                scale=scale,
                background=background,
                custom_css=custom_css,
                padding=padding,
            )
        )
    except Exception as exc:
        return jsonify({"error": f"Mermaid render failed: {exc}", "success": False}), 400

    if response_type == "binary" or request.args.get("direct") == "1":
        return send_file(
            io.BytesIO(img_bytes),
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename,
        )

    token = str(uuid.uuid4())
    downloads_store.put(
        token,
        StoredDownload(
            data=img_bytes,
            filename=filename,
            mimetype=mimetype,
            created_at=time.time(),
        )
    )
    return jsonify({
        "success": True,
        "token": token,
        "filename": filename,
        "format": fmt,
        "size_bytes": len(img_bytes),
        "download_url": url_for("serve_download", token=token),
    })


@app.route("/api/mermaid/extract", methods=["POST"])
def api_mermaid_extract():
    """Extract and render all Mermaid diagrams from a Markdown file to ZIP."""
    if "file" in request.files:
        md_file = request.files["file"]
        md_text = md_file.read().decode("utf-8", errors="replace")
    elif request.content_type and "application/json" in request.content_type:
        data = request.get_json(silent=True) or {}
        md_text = data.get("markdown", "")
    else:
        md_text = request.form.get("markdown", "")

    if not md_text.strip():
        return jsonify({"error": "No Markdown content provided", "success": False}), 400

    fmt = str(request.form.get("format") or "png").lower().strip(".")
    quality = str(request.form.get("quality") or "8k").lower().strip()
    theme = str(request.form.get("theme") or "oled_pitch_black").lower().strip()
    background = request.form.get("background") or request.form.get("bg")
    prefix = str(request.form.get("prefix") or "diagram_")
    include_raw = str(request.form.get("include_raw", "false")).lower() in ("true", "1")
    custom_name = request.form.get("filename", "")
    zip_name = sanitize_filename(custom_name, "extracted-diagrams.zip", ".zip")

    try:
        zip_bytes, manifest = extract_and_render_markdown_zip(
            markdown_text=md_text,
            fmt=fmt,
            quality=quality,
            theme=theme,
            background=background,
            prefix=prefix,
            include_raw=include_raw,
        )
    except Exception as exc:
        return jsonify({"error": f"Diagram batch extraction failed: {exc}", "success": False}), 400

    token = str(uuid.uuid4())
    downloads_store.put(
        token,
        StoredDownload(
            data=zip_bytes,
            filename=zip_name,
            mimetype="application/zip",
            created_at=time.time(),
        )
    )
    return jsonify({
        "success": True,
        "token": token,
        "filename": zip_name,
        "count": len(manifest),
        "diagrams": manifest,
        "download_url": url_for("serve_download", token=token),
    })


# ── Mermaid → Video Studio ────────────────────────────────────────────

@app.route("/api/mermaid2video", methods=["POST"])
def api_mermaid2video():
    """Convert Mermaid diagram into Ultra-HD MP4, WebM, or GIF video animation."""
    if request.content_type and "application/json" in request.content_type:
        data = request.get_json(silent=True) or {}
    else:
        data = request.form

    diagram = data.get("diagram") or data.get("mermaid") or data.get("code") or ""
    if not diagram.strip():
        return jsonify({"error": "No Mermaid diagram source provided", "success": False}), 400

    direction = data.get("direction", "left-to-right").lower()
    quality = data.get("quality", "4k").lower()
    aspect = data.get("aspect", "16:9").lower()
    fmt = data.get("format", "mp4").lower()
    theme = data.get("theme", "oled_pitch_black").lower()
    custom_name = data.get("filename", "")
    is_async = str(data.get("async", "false")).lower() in ("true", "1")

    speed_raw = str(data.get("speed", "1.0")).lower().rstrip("x")
    try:
        speed = float(speed_raw)
    except ValueError:
        speed = 1.0

    try:
        fps = int(data.get("fps", 60))
    except (ValueError, TypeError):
        fps = 60

    duration = None
    if data.get("duration"):
        try:
            duration = float(data.get("duration"))
        except ValueError:
            duration = None

    if fmt not in ("mp4", "gif", "webm"):
        fmt = "mp4"

    ext = f".{fmt}"
    filename = sanitize_filename(custom_name, f"mermaid-animation{ext}", ext)

    config = VideoConfig(
        diagram=diagram,
        direction=direction,
        speed=speed,
        fps=fps,
        quality=quality,
        aspect=aspect,
        format=fmt,
        theme=theme,
        duration=duration,
        hold_seconds=float(data.get("hold_seconds", 2.0)),
        background=str(data.get("background", "void")),
    )

    renderer = MermaidVideoRenderer(config)

    if is_async:
        job_id = str(uuid.uuid4())
        video_jobs[job_id] = {
            "status": "processing",
            "progress": 0,
            "filename": filename,
            "created_at": time.time(),
        }

        def _bg_task():
            def _prog(p: float):
                if job_id in video_jobs:
                    video_jobs[job_id]["progress"] = int(p * 100)

            try:
                video_bytes = asyncio.run(renderer.render_to_bytes(progress_callback=_prog))
                token = str(uuid.uuid4())
                mimetype = "image/gif" if fmt == "gif" else f"video/{fmt}"
                downloads_store.put(
                    token,
                    StoredDownload(
                        data=video_bytes,
                        filename=filename,
                        mimetype=mimetype,
                        created_at=time.time(),
                    ),
                )
                video_jobs[job_id]["status"] = "completed"
                video_jobs[job_id]["token"] = token
                video_jobs[job_id]["download_url"] = url_for("serve_download", token=token)
            except Exception as e:
                video_jobs[job_id]["status"] = "failed"
                video_jobs[job_id]["error"] = str(e)

        import threading
        threading.Thread(target=_bg_task, daemon=True).start()

        return jsonify({
            "success": True,
            "job_id": job_id,
            "status": "processing",
            "status_url": url_for("api_mermaid2video_status", job_id=job_id),
        }), 202

    # Synchronous Execution
    try:
        video_bytes = asyncio.run(renderer.render_to_bytes())
        token = str(uuid.uuid4())
        mimetype = "image/gif" if fmt == "gif" else f"video/{fmt}"
        downloads_store.put(
            token,
            StoredDownload(
                data=video_bytes,
                filename=filename,
                mimetype=mimetype,
                created_at=time.time(),
            ),
        )
        return jsonify({
            "success": True,
            "token": token,
            "filename": filename,
            "format": fmt,
            "size_bytes": len(video_bytes),
            "download_url": url_for("serve_download", token=token),
        })
    except Exception as err:
        return jsonify({"error": f"Failed to render video: {err}", "success": False}), 500


@app.route("/api/mermaid2video/status/<job_id>")
def api_mermaid2video_status(job_id: str):
    """Poll asynchronous video rendering progress."""
    job = video_jobs.get(job_id)
    if not job:
        abort(404)
    return jsonify(job)


# ── PDF → Images ─────────────────────────────────────────────────────

@app.route("/pdf2img")
def pdf2img_tool():
    return render_template("pdf2img.html")


@app.route("/api/pdf2img", methods=["POST"])
def api_pdf2img():
    if "file" not in request.files:
        return jsonify({"error": "No PDF file uploaded"}), 400

    file = request.files["file"]
    fmt = request.form.get("format", "png").lower()
    dpi = int(request.form.get("dpi", 300))
    custom_name = request.form.get("filename", "")
    filename = sanitize_filename(custom_name, "inkpress-pages.zip", ".zip")

    try:
        pdf_bytes = file.read()
        zip_bytes = extract_pdf_to_images(pdf_bytes, fmt=fmt, dpi=dpi, max_pages=200)
    except Exception as exc:
        return jsonify({"error": f"Extraction failed: {exc}"}), 400

    token = str(uuid.uuid4())
    downloads_store.put(
        token,
        StoredDownload(
            data=zip_bytes,
            filename=filename,
            mimetype="application/zip",
            created_at=time.time(),
        )
    )
    return jsonify({"token": token})


# ── Images → PDF ─────────────────────────────────────────────────────

@app.route("/img2pdf")
def img2pdf_tool():
    return render_template("img2pdf.html")


@app.route("/api/img2pdf", methods=["POST"])
def api_img2pdf():
    files = request.files.getlist("images")
    if not files:
        return jsonify({"error": "No images uploaded"}), 400

    order_str = request.form.get("order", "")
    if order_str:
        try:
            order = [int(x) for x in order_str.split(",")]
            files = [files[i] for i in order if i < len(files)]
        except Exception:
            pass

    custom_name = request.form.get("filename", "")
    filename = sanitize_filename(custom_name, "inkpress-combined.pdf", ".pdf")

    page_size = request.form.get("page_size", "A4").upper()
    orientation = request.form.get("orientation", "portrait").lower()
    margin_mm = max(0, min(int(request.form.get("margin", 10)), 50))
    quality = max(10, min(int(request.form.get("quality", 80)), 100))

    images = []
    for f in files:
        try:
            img = prepare_image(f.read(), max_dim=2500, background_color=(0, 0, 0))
            images.append(img)
        except Exception:
            continue

    if not images:
        return jsonify({"error": "No valid images could be parsed"}), 400

    pdf_bytes = convert_images_to_pdf_bytes(
        images=images,
        page_size=page_size,
        orientation=orientation,
        margin_mm=margin_mm,
        quality=quality,
        bg_color=(0.0, 0.0, 0.0),
    )

    token = str(uuid.uuid4())
    downloads_store.put(
        token,
        StoredDownload(
            data=pdf_bytes,
            filename=filename,
            mimetype="application/pdf",
            created_at=time.time(),
        )
    )
    return jsonify({"token": token})


@app.route("/favicon.ico")
def favicon():
    svg_icon = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="20" fill="#050505"/>
  <rect x="20" y="20" width="60" height="60" rx="8" fill="#161616" stroke="#ff3300" stroke-width="4"/>
  <text x="50" y="58" font-family="system-ui, sans-serif" font-size="28" font-weight="900" fill="#ffffff" text-anchor="middle">BP</text>
</svg>"""
    return Response(svg_icon, mimetype="image/svg+xml")


def main(open_browser: bool = True) -> None:
    port = int(os.environ.get("PORT", 5000))
    host = os.environ.get("HOST", "127.0.0.1")
    debug = os.environ.get("FLASK_ENV") == "development"

    print()
    print("  +-- Inkpress Production Server ---------+")
    print(f"  |   http://{host}:{port}                    |")
    print("  |   (Multi-threaded WSGI - Ctrl+C to stop) |")
    print("  +---------------------------------------+")
    print()

    if open_browser and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        import webbrowser
        from threading import Timer
        Timer(0.8, lambda: webbrowser.open(f"http://localhost:{port}")).start()

    if debug:
        app.run(host=host, port=port, debug=True)
    else:
        try:
            from waitress import serve
            serve(app, host=host, port=port, threads=8, _quiet=False)
        except ImportError:
            import logging
            log = logging.getLogger("werkzeug")
            log.setLevel(logging.ERROR)
            app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()
