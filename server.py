#!/usr/bin/env python3
"""
BlackPDF — Phase 2 Web Server
Multi-tool: Markdown→PDF, PDF→Images, Images→PDF

Uses token-based GET download for reliable filenames in Chrome.
"""

import io
import os
import re
import uuid
import zipfile
import asyncio
from pathlib import Path

import fitz                       # PyMuPDF
import markdown
from PIL import Image as PILImage
from flask import (
    Flask, render_template, request, jsonify,
    send_file, abort, redirect, url_for
)
from playwright.async_api import async_playwright

app = Flask(
    __name__,
    static_folder="static",
    template_folder="templates",
)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB

# ── Temp download store (token → file data) ──────────────────────────
_downloads = {}  # {token: {"data": bytes, "filename": str, "mimetype": str}}



@app.route("/api/download/<token>")
def serve_download(token):
    """Serve a generated file via GET — Chrome always respects this filename."""
    if token not in _downloads:
        abort(404)
    info = _downloads.pop(token)
    return send_file(
        io.BytesIO(info["data"]),
        mimetype=info["mimetype"],
        as_attachment=True,
        download_name=info["filename"],
    )


# ── Markdown config ──────────────────────────────────────────────────
MD_EXTENSIONS = [
    "extra",
    "codehilite",
    "toc",
    "smarty",
    "sane_lists",
]

MD_EXTENSION_CONFIGS_BLACK = {
    "codehilite": {
        "noclasses": True,
        "pygments_style": "monokai",
        "linenums": False,
        "guess_lang": True,
    },
    "toc": {"permalink": False},
}

MD_EXTENSION_CONFIGS_WHITE = {
    "codehilite": {
        "noclasses": True,
        "pygments_style": "friendly",
        "linenums": False,
        "guess_lang": True,
    },
    "toc": {"permalink": False},
}

# Default (backward-compat)
MD_EXTENSION_CONFIGS = MD_EXTENSION_CONFIGS_BLACK

# Protect LaTeX math delimiters from Markdown processing
_MATH_PLACEHOLDERS = {}
_PH_COUNTER = 0

def _protect_math(text: str) -> str:
    global _PH_COUNTER
    _MATH_PLACEHOLDERS.clear()
    _PH_COUNTER = 0

    def _replace(m):
        global _PH_COUNTER
        _PH_COUNTER += 1
        key = f"MATH_PH_{_PH_COUNTER}"
        _MATH_PLACEHOLDERS[key] = m.group(0)
        return f'<span data-math="{key}"></span>'

    text = re.sub(r'\$\$(.+?)\$\$', _replace, text, flags=re.DOTALL)
    text = re.sub(r'(?<!\\)\$([^\$\n]+?)(?<!\\)\$', _replace, text)
    return text


def _restore_math(html: str) -> str:
    for key, original in _MATH_PLACEHOLDERS.items():
        html = html.replace(f'<span data-math="{key}"></span>', original)
    return html


def md_to_html(text: str, theme: str = "black") -> str:
    ext_configs = MD_EXTENSION_CONFIGS_WHITE if theme == "white" else MD_EXTENSION_CONFIGS_BLACK
    text = _protect_math(text)
    md = markdown.Markdown(
        extensions=MD_EXTENSIONS,
        extension_configs=ext_configs,
        output_format="html5",
    )
    html = md.convert(text)
    return _restore_math(html)


# ── PDF rendering ────────────────────────────────────────────────────
PDF_CSS_BLACK = (Path(__file__).parent / "static" / "pdf.css").read_text(encoding="utf-8")
PDF_CSS_WHITE = (Path(__file__).parent / "static" / "pdf-white.css").read_text(encoding="utf-8")
# Keep legacy alias for any future import references
PDF_CSS = PDF_CSS_BLACK

KATEX_CDN = (
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">'
    '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>'
    '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/contrib/auto-render.min.js" '
    'onload="renderMathInElement(document.body, {delimiters: ['
    "{left: '$$', right: '$$', display: true},"
    "{left: '$', right: '$', display: false},"
    "{left: '\\\\(', right: '\\\\)', display: false},"
    "{left: '\\\\[', right: '\\\\]', display: true}"
    ']});"></script>'
)

PDF_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
{katex}
<style>{css}</style>
</head>
<body>{body}</body>
</html>
"""


async def _render_pdf(html: str) -> bytes:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html, wait_until="networkidle")
        await page.wait_for_timeout(1000)
        pdf_bytes = await page.pdf(
            format="A4",
            print_background=True,
            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
        )
        await browser.close()
    return pdf_bytes


def _sanitize_filename(name: str, default: str, ext: str) -> str:
    """Clean a user-provided filename and ensure correct extension."""
    name = name.strip() if name else ""
    if not name:
        return default
    # Remove dangerous chars
    name = re.sub(r'[<>:"/\\|?*]', '', name)
    name = name.strip('. ')
    if not name:
        return default
    # Ensure correct extension
    if not name.lower().endswith(ext.lower()):
        name += ext
    return name


# ── Routes ───────────────────────────────────────────────────────────

@app.route("/")
def landing():
    return render_template("landing.html")


# ── Markdown → PDF ───────────────────────────────────────────────────

@app.route("/md")
def md_tool():
    return render_template("md.html")


@app.route("/preview", methods=["POST"])
def preview():
    md_text = request.json.get("markdown", "")
    html = md_to_html(md_text)
    return jsonify({"html": html})


@app.route("/download", methods=["POST"])
def download():
    """Generate PDF → store with token → 303 redirect to GET download."""
    if request.content_type and 'application/json' in request.content_type:
        md_text = request.json.get("markdown", "")
        custom_name = request.json.get("filename", "")
        theme = request.json.get("theme", "black").lower()
    else:
        md_text = request.form.get("markdown", "")
        custom_name = request.form.get("filename", "")
        theme = request.form.get("theme", "black").lower()

    if theme not in ("black", "white"):
        theme = "black"

    filename = _sanitize_filename(custom_name, "blackpdf-export.pdf", ".pdf")

    pdf_css = PDF_CSS_WHITE if theme == "white" else PDF_CSS_BLACK
    body = md_to_html(md_text, theme=theme)
    full_html = PDF_HTML.format(css=pdf_css, body=body, katex=KATEX_CDN)
    pdf_bytes = asyncio.run(_render_pdf(full_html))

    token = str(uuid.uuid4())
    _downloads[token] = {
        "data": pdf_bytes,
        "filename": filename,
        "mimetype": "application/pdf",
    }
    return redirect(url_for("serve_download", token=token), code=303)


# ── PDF → Images ─────────────────────────────────────────────────────

@app.route("/pdf2img")
def pdf2img_tool():
    return render_template("pdf2img.html")


@app.route("/api/pdf2img", methods=["POST"])
def api_pdf2img():
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["file"]
    fmt = request.form.get("format", "png").lower()
    if fmt not in ("png", "jpg", "webp"):
        fmt = "png"

    dpi = int(request.form.get("dpi", 300))
    custom_name = request.form.get("filename", "")
    filename = _sanitize_filename(custom_name, "blackpdf-pages.zip", ".zip")

    try:
        pdf_bytes = file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception:
        return jsonify({"error": "Invalid PDF file"}), 400

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, page in enumerate(doc):
            mat = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=mat, alpha=False)

            img_buf = io.BytesIO()
            if fmt == "png":
                img_buf.write(pix.tobytes("png"))
                ext = "png"
            elif fmt == "jpg":
                img_buf.write(pix.tobytes("jpeg"))
                ext = "jpg"
            else:
                pil_img = PILImage.frombytes("RGB", [pix.width, pix.height], pix.samples)
                pil_img.save(img_buf, "WEBP", quality=95, method=6)
                ext = "webp"

            zf.writestr(f"page_{i + 1:03d}.{ext}", img_buf.getvalue())

    doc.close()
    buf.seek(0)

    token = str(uuid.uuid4())
    _downloads[token] = {
        "data": buf.getvalue(),
        "filename": filename,
        "mimetype": "application/zip",
    }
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
        except (ValueError, IndexError):
            pass

    custom_name = request.form.get("filename", "")
    filename = _sanitize_filename(custom_name, "blackpdf-combined.pdf", ".pdf")

    page_size = request.form.get("page_size", "A4").upper()
    orientation = request.form.get("orientation", "portrait").lower()
    margin_mm = int(request.form.get("margin", 10))

    SIZES = {
        "A4": (595, 842),
        "LETTER": (612, 792),
        "A3": (842, 1191),
    }
    pw, ph = SIZES.get(page_size, (595, 842))
    if orientation == "landscape":
        pw, ph = ph, pw

    margin_pt = margin_mm * 2.835
    usable_w = pw - 2 * margin_pt
    usable_h = ph - 2 * margin_pt

    images = []
    for f in files:
        try:
            img = PILImage.open(f.stream)
            if img.mode == "RGBA":
                bg = PILImage.new("RGB", img.size, (0, 0, 0))
                bg.paste(img, mask=img.split()[3])
                img = bg
            elif img.mode != "RGB":
                img = img.convert("RGB")
            images.append(img)
        except Exception:
            continue

    if not images:
        return jsonify({"error": "No valid images found"}), 400

    pdf_doc = fitz.open()
    for img in images:
        page = pdf_doc.new_page(width=pw, height=ph)
        page.draw_rect(fitz.Rect(0, 0, pw, ph), color=None, fill=(0, 0, 0))

        img_buf = io.BytesIO()
        img.save(img_buf, "PNG")
        img_buf.seek(0)

        iw, ih = img.size
        scale = min(usable_w / iw, usable_h / ih)
        nw, nh = iw * scale, ih * scale
        x = margin_pt + (usable_w - nw) / 2
        y = margin_pt + (usable_h - nh) / 2

        page.insert_image(fitz.Rect(x, y, x + nw, y + nh), stream=img_buf.read())

    buf = io.BytesIO()
    pdf_doc.save(buf)
    pdf_doc.close()
    buf.seek(0)

    token = str(uuid.uuid4())
    _downloads[token] = {
        "data": buf.getvalue(),
        "filename": filename,
        "mimetype": "application/pdf",
    }
    return jsonify({"token": token})


if __name__ == "__main__":
    import webbrowser
    from threading import Timer

    def open_browser():
        webbrowser.open("http://localhost:5000")

    print()
    print("  ┌─ BlackPDF ──────────────────────────┐")
    print("  │  http://localhost:5000               │")
    print("  └──────────────────────────────────────┘")
    print()

    # Only open browser in the Werkzeug reloader child (not the parent watcher process)
    # This prevents two tabs from opening in debug mode
    import os
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        Timer(1.2, open_browser).start()

    app.run(debug=True, port=5000)
