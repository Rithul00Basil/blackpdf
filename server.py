#!/usr/bin/env python3
"""
BlackPDF — Phase 2 Web Server
Multi-tool: Markdown→PDF, PDF→Images, Images→PDF

Uses token-based GET download for reliable filenames in Chrome.
"""

import io
import os
import json
import re
import uuid
import zipfile
import asyncio
from html import escape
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
_MERMAID_PLACEHOLDERS = {}
_MERMAID_COUNTER = 0

_MERMAID_FENCE_PATTERN = re.compile(
    r"^[ \t]*((?:`{3,}|~{3,}))[ \t]*mermaid(?:[ \t]+[^\r\n]*)?[ \t]*\r?\n(.*?)\r?\n[ \t]*\1[ \t]*$",
    re.IGNORECASE | re.MULTILINE | re.DOTALL,
)
_MERMAID_FENCE_HEADER_PATTERN = re.compile(
    r"^[ \t]*((?:`{3,}|~{3,}))[ \t]*\r?\n[ \t]*mermaid(?:[ \t]+[^\r\n]*)?[ \t]*\r?\n(.*?)\r?\n[ \t]*\1[ \t]*$",
    re.IGNORECASE | re.MULTILINE | re.DOTALL,
)

_ADMONITION_TYPES = {
    "note": "Note",
    "warning": "Warning",
    "important": "Important",
    "tip": "Tip",
    "caution": "Caution",
}

_BLOCKQUOTE_PATTERN = re.compile(r"<blockquote>\s*(.*?)\s*</blockquote>", re.IGNORECASE | re.DOTALL)
_FIRST_PARAGRAPH_PATTERN = re.compile(r"^\s*<p>(.*?)</p>(.*)$", re.IGNORECASE | re.DOTALL)
_ADMONITION_MARKER_PATTERN = re.compile(
    r"^\s*\[!(NOTE|WARNING|IMPORTANT|TIP|CAUTION)\]\s*(.*)$",
    re.IGNORECASE | re.DOTALL,
)


def _protect_mermaid(text: str) -> str:
    global _MERMAID_COUNTER
    _MERMAID_PLACEHOLDERS.clear()
    _MERMAID_COUNTER = 0

    def _replace(m):
        global _MERMAID_COUNTER
        _MERMAID_COUNTER += 1
        key = f"MERMAID_PH_{_MERMAID_COUNTER}"
        _MERMAID_PLACEHOLDERS[key] = m.group(2).strip("\r\n")
        return f'\n<div data-mermaid-placeholder="{key}"></div>\n'

    text = _MERMAID_FENCE_PATTERN.sub(_replace, text)
    text = _MERMAID_FENCE_HEADER_PATTERN.sub(_replace, text)
    return text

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


def _restore_mermaid(html: str) -> str:
    for key, source in _MERMAID_PLACEHOLDERS.items():
        safe_source = escape(source)
        rendered_block = (
            '<pre class="mermaid-source"><code class="language-mermaid">'
            f"{safe_source}"
            "</code></pre>"
        )
        html = html.replace(f'<div data-mermaid-placeholder="{key}"></div>', rendered_block)
    return html


def _transform_admonitions(html: str) -> str:
    def _replace_blockquote(m):
        inner = m.group(1).strip()
        first_para = _FIRST_PARAGRAPH_PATTERN.match(inner)
        if not first_para:
            return m.group(0)

        first_para_html = first_para.group(1).strip()
        remaining_html = first_para.group(2).strip()

        marker = _ADMONITION_MARKER_PATTERN.match(first_para_html)
        if not marker:
            return m.group(0)

        level = marker.group(1).lower()
        title = _ADMONITION_TYPES[level]
        lead_html = marker.group(2).strip()

        body_parts = []
        if lead_html:
            body_parts.append(f"<p>{lead_html}</p>")
        if remaining_html:
            body_parts.append(remaining_html)

        body_html = "".join(body_parts)
        return (
            f'<div class="admonition admonition-{level}">'
            f'<p class="admonition-title">{title}</p>'
            f"{body_html}"
            "</div>"
        )

    return _BLOCKQUOTE_PATTERN.sub(_replace_blockquote, html)


def md_to_html(text: str, theme: str = "black") -> str:
    ext_configs = MD_EXTENSION_CONFIGS_WHITE if theme == "white" else MD_EXTENSION_CONFIGS_BLACK
    text = _protect_mermaid(text)
    text = _protect_math(text)
    md = markdown.Markdown(
        extensions=MD_EXTENSIONS,
        extension_configs=ext_configs,
        output_format="html5",
    )
    html = md.convert(text)
    html = _restore_mermaid(html)
    html = _restore_math(html)
    return _transform_admonitions(html)


# ── PDF rendering ────────────────────────────────────────────────────
PDF_CSS_BLACK = (Path(__file__).parent / "static" / "pdf.css").read_text(encoding="utf-8")
PDF_CSS_WHITE = (Path(__file__).parent / "static" / "pdf-white.css").read_text(encoding="utf-8")
# Keep legacy alias for any future import references
PDF_CSS = PDF_CSS_BLACK

KATEX_CDN = (
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">'
    '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>'
    '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/contrib/auto-render.min.js"></script>'
)

MERMAID_CDN = (
    '<script defer src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>'
)

CLIENT_RENDER_BOOTSTRAP = """\
<script>
window.__blackpdfRenderReady = false;
window.__blackpdfMermaidExpected = 0;
window.__blackpdfMermaidRendered = 0;
window.__blackpdfMermaidError = "";

(async () => {
  const MATH_DELIMITERS = [
    { left: "$$", right: "$$", display: true },
    { left: "$", right: "$", display: false },
    { left: "\\\\(", right: "\\\\)", display: false },
    { left: "\\\\[", right: "\\\\]", display: true }
  ];

  const waitFor = (predicate, timeoutMs = 12000) =>
    new Promise((resolve, reject) => {
      const start = Date.now();
      const tick = () => {
        if (predicate()) {
          resolve(true);
          return;
        }
        if (Date.now() - start > timeoutMs) {
          reject(new Error("Timed out waiting for client-side renderer"));
          return;
        }
        setTimeout(tick, 25);
      };
      tick();
    });

  const renderMath = async () => {
    try {
      await waitFor(() => typeof window.renderMathInElement === "function", 10000);
      window.renderMathInElement(document.body, {
        delimiters: MATH_DELIMITERS,
        throwOnError: false
      });
    } catch (err) {
      console.warn("KaTeX render skipped:", err);
    }
  };

  const MERMAID_KEYWORD = /^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|erDiagram|journey|gantt|pie|mindmap|timeline|gitGraph|quadrantChart|xychart(?:-beta)?|requirementDiagram|C4Context|C4Container|C4Component|C4Dynamic|C4Deployment)\\b/i;
  const MERMAID_HEADER_LINE = /^\\s*mermaid(?:\\s+[^\\n]*)?\\s*\\n/i;
  const normalizeMermaidSource = (source) =>
    (source || "").replace(/\\r\\n/g, "\\n").replace(MERMAID_HEADER_LINE, "").trim();

  const collectMermaidBlocks = () => {
    const found = [];
    const seenNodes = new Set();

    Array.from(document.querySelectorAll("pre code.language-mermaid")).forEach((code) => {
      const pre = code.closest("pre");
      const node = pre || code;
      if (seenNodes.has(node)) return;
      seenNodes.add(node);
      const source = normalizeMermaidSource(code.textContent || "");
      if (!source) return;
      found.push({ source, node });
    });

    Array.from(document.querySelectorAll(".codehilite")).forEach((wrapper) => {
      const code = wrapper.querySelector("pre code");
      if (!code) return;
      const source = normalizeMermaidSource(code.textContent || "");
      if (!MERMAID_KEYWORD.test(source.trimStart())) return;
      if (seenNodes.has(wrapper)) return;
      seenNodes.add(wrapper);
      found.push({ source, node: wrapper });
    });

    return found;
  };

  const renderMermaid = async () => {
    const sourceBlocks = collectMermaidBlocks();
    window.__blackpdfMermaidExpected = sourceBlocks.length;
    if (!sourceBlocks.length) {
      window.__blackpdfMermaidRendered = 0;
      return;
    }

    await waitFor(() => !!window.mermaid, 10000);
    window.mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      theme: "__MERMAID_THEME__"
    });

    const nodes = sourceBlocks.map((item, index) => {
      const host = document.createElement("div");
      host.className = "mermaid";
      host.setAttribute("data-mermaid-block", String(index));
      host.textContent = item.source || "";
      item.node.replaceWith(host);
      return host;
    });

    try {
      await window.mermaid.run({ nodes });
    } catch (firstError) {
      // Compatibility fallback for Mermaid API variants.
      await window.mermaid.run({ querySelector: ".mermaid" });
      console.warn("Mermaid.run(nodes) fallback path used:", firstError);
    }

    window.__blackpdfMermaidRendered = document.querySelectorAll(".mermaid svg").length;
  };

  try {
    await renderMath();
    await renderMermaid();
  } catch (err) {
    window.__blackpdfMermaidError = String(err);
    console.error("BlackPDF render pipeline failed:", err);
  } finally {
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    window.__blackpdfRenderReady = true;
  }
})();
</script>
"""

PDF_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
{katex}
{mermaid}
<style>{css}</style>
</head>
<body>
{body}
{render_bootstrap}
</body>
</html>
"""

MERMAID_IMAGE_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{mermaid}
<style>
html, body {{
  margin: 0;
  padding: 0;
  background: __MERMAID_BG__;
}}
#frame {{
  display: inline-block;
  padding: 24px;
}}
#diagram {{
  display: inline-block;
}}
#diagram svg {{
  display: block;
  max-width: none;
  height: auto;
}}
</style>
</head>
<body>
<div id="frame"><div id="diagram" class="mermaid"></div></div>
<script>
window.__blackpdfMermaidImageReady = false;
window.__blackpdfMermaidImageError = "";

(async () => {{
  const SOURCE = __MERMAID_SOURCE__;
  const THEME = "__MERMAID_THEME__";
  const host = document.getElementById("diagram");
  host.textContent = SOURCE;

  const waitFor = (predicate, timeoutMs = 12000) =>
    new Promise((resolve, reject) => {{
      const start = Date.now();
      const tick = () => {{
        if (predicate()) {{
          resolve(true);
          return;
        }}
        if (Date.now() - start > timeoutMs) {{
          reject(new Error("Timed out waiting for Mermaid"));
          return;
        }}
        setTimeout(tick, 25);
      }};
      tick();
    }});

  try {{
    await waitFor(() => !!window.mermaid, 10000);
    window.mermaid.initialize({{
      startOnLoad: false,
      securityLevel: "loose",
      theme: THEME,
      flowchart: {{
        htmlLabels: false,
        useMaxWidth: false
      }}
    }});

    try {{
      await window.mermaid.run({{ nodes: [host] }});
    }} catch (firstError) {{
      await window.mermaid.run({{ querySelector: "#diagram.mermaid" }});
      console.warn("Mermaid.run(nodes) fallback path used:", firstError);
    }}
  }} catch (err) {{
    window.__blackpdfMermaidImageError = String(err);
    console.error("Mermaid image render failed:", err);
  }} finally {{
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    window.__blackpdfMermaidImageReady = true;
  }}
}})();
</script>
</body>
</html>
"""


def _build_mermaid_image_html(source: str, theme: str) -> str:
    mermaid_theme = "default" if theme == "light" else "dark"
    bg = "#ffffff" if theme == "light" else "#0d1117"
    return (
        MERMAID_IMAGE_HTML.format(mermaid=MERMAID_CDN)
        .replace("__MERMAID_THEME__", mermaid_theme)
        .replace("__MERMAID_SOURCE__", json.dumps(source))
        .replace("__MERMAID_BG__", bg)
    )


MERMAID_PNG_MIN_LONG_SIDE = 3840
MERMAID_PNG_DEFAULT_LONG_SIDE = 7680
MERMAID_PNG_MAX_LONG_SIDE = 7680
MERMAID_PNG_FRAME_PADDING = 64
MERMAID_MAX_VIEWPORT = 12000


async def _render_pdf(html: str) -> bytes:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html, wait_until="networkidle")
        try:
            await page.wait_for_function(
                "window.__blackpdfRenderReady === true && "
                "(window.__blackpdfMermaidExpected || 0) <= (window.__blackpdfMermaidRendered || 0)",
                timeout=25000,
            )
        except Exception:
            await page.evaluate(
                """async () => {
                    if (window.mermaid) {
                        try {
                            await window.mermaid.run({ querySelector: ".mermaid" });
                        } catch (err) {
                            console.error("Mermaid fallback rerender failed:", err);
                        }
                    }
                    window.__blackpdfMermaidRendered = document.querySelectorAll(".mermaid svg").length;
                }"""
            )
            try:
                await page.wait_for_function(
                    "(window.__blackpdfMermaidExpected || 0) <= (window.__blackpdfMermaidRendered || 0)",
                    timeout=10000,
                )
            except Exception:
                await page.wait_for_timeout(1600)
        pdf_bytes = await page.pdf(
            format="A4",
            print_background=True,
            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
        )
        await browser.close()
    return pdf_bytes


async def _render_mermaid_image(
    source: str,
    fmt: str = "png",
    theme: str = "dark",
    target_long_side: int = MERMAID_PNG_DEFAULT_LONG_SIDE,
) -> bytes:
    html = _build_mermaid_image_html(source, theme=theme)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport={"width": 3200, "height": 2400},
            device_scale_factor=1,
        )
        page = await context.new_page()
        await page.set_content(html, wait_until="networkidle")
        await page.wait_for_function("window.__blackpdfMermaidImageReady === true", timeout=25000)

        err = await page.evaluate("window.__blackpdfMermaidImageError || ''")
        if err:
            await context.close()
            await browser.close()
            raise RuntimeError(err)

        svg_markup = await page.evaluate(
            """() => {
                const svg = document.querySelector('#diagram svg');
                if (!svg) return '';

                const clone = svg.cloneNode(true);
                if (!clone.getAttribute('xmlns')) {
                    clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
                }
                if (!clone.getAttribute('xmlns:xlink')) {
                    clone.setAttribute('xmlns:xlink', 'http://www.w3.org/1999/xlink');
                }

                const serializer = new XMLSerializer();
                let xml = serializer.serializeToString(clone);
                if (!xml.startsWith('<?xml')) {
                    xml = '<?xml version="1.0" encoding="UTF-8"?>\\n' + xml;
                }
                return xml;
            }"""
        )
        if not svg_markup:
            await context.close()
            await browser.close()
            raise RuntimeError("Mermaid could not produce an SVG.")

        if fmt == "svg":
            await context.close()
            await browser.close()
            return svg_markup.encode("utf-8")

        metrics = await page.evaluate(
            """() => {
                const svg = document.querySelector('#diagram svg');
                if (!svg) return null;

                const rect = svg.getBoundingClientRect();
                const vb = svg.viewBox && svg.viewBox.baseVal ? svg.viewBox.baseVal : null;
                const width = rect.width || (vb ? vb.width : 0) || 1;
                const height = rect.height || (vb ? vb.height : 0) || 1;
                return { width, height };
            }"""
        )
        if not metrics:
            await context.close()
            await browser.close()
            raise RuntimeError("Unable to measure Mermaid SVG dimensions.")

        width = max(float(metrics["width"]), 1.0)
        height = max(float(metrics["height"]), 1.0)
        long_side = max(width, height)

        clamped_target_long_side = max(
            MERMAID_PNG_MIN_LONG_SIDE,
            min(int(target_long_side), MERMAID_PNG_MAX_LONG_SIDE),
        )
        scale = 1.0 if long_side >= clamped_target_long_side else (clamped_target_long_side / long_side)

        target_w = max(1, int(round(width * scale)))
        target_h = max(1, int(round(height * scale)))

        await page.evaluate(
            """(dims) => {
                const svg = document.querySelector('#diagram svg');
                const frame = document.getElementById('frame');
                if (!svg || !frame) return;
                svg.style.maxWidth = 'none';
                svg.style.width = `${dims.width}px`;
                svg.style.height = `${dims.height}px`;
                frame.style.padding = `${dims.padding}px`;
            }""",
            {"width": target_w, "height": target_h, "padding": MERMAID_PNG_FRAME_PADDING},
        )

        viewport_w = min(max(target_w + (MERMAID_PNG_FRAME_PADDING * 2) + 80, 1200), MERMAID_MAX_VIEWPORT)
        viewport_h = min(max(target_h + (MERMAID_PNG_FRAME_PADDING * 2) + 80, 1200), MERMAID_MAX_VIEWPORT)
        await page.set_viewport_size({"width": viewport_w, "height": viewport_h})
        await page.wait_for_timeout(80)

        png_bytes = await page.locator("#frame").screenshot(type="png")
        await context.close()
        await browser.close()
        return png_bytes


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
    theme = request.json.get("theme", "black").lower()
    if theme not in ("black", "white"):
        theme = "black"
    html = md_to_html(md_text, theme=theme)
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
    mermaid_theme = "default" if theme == "white" else "dark"

    full_html = PDF_HTML.format(
        css=pdf_css,
        body=body,
        katex=KATEX_CDN,
        mermaid=MERMAID_CDN,
        render_bootstrap=CLIENT_RENDER_BOOTSTRAP.replace("__MERMAID_THEME__", mermaid_theme),
    )
    pdf_bytes = asyncio.run(_render_pdf(full_html))

    token = str(uuid.uuid4())
    _downloads[token] = {
        "data": pdf_bytes,
        "filename": filename,
        "mimetype": "application/pdf",
    }
    return redirect(url_for("serve_download", token=token), code=303)


# ── Mermaid → Image ───────────────────────────────────────────────────

@app.route("/mermaid2img")
def mermaid2img_tool():
    return render_template("mermaid2img.html")


@app.route("/api/mermaid2img", methods=["POST"])
def api_mermaid2img():
    if request.content_type and 'application/json' in request.content_type:
        diagram = request.json.get("diagram", "")
        fmt = request.json.get("format", "png").lower()
        theme = request.json.get("theme", "dark").lower()
        custom_name = request.json.get("filename", "")
        quality = str(request.json.get("quality", "8k")).lower()
    else:
        diagram = request.form.get("diagram", "")
        fmt = request.form.get("format", "png").lower()
        theme = request.form.get("theme", "dark").lower()
        custom_name = request.form.get("filename", "")
        quality = str(request.form.get("quality", "8k")).lower()

    if not diagram.strip():
        return jsonify({"error": "No Mermaid source provided"}), 400

    if fmt not in ("png", "svg"):
        fmt = "png"

    if theme not in ("dark", "light"):
        theme = "dark"

    if quality in ("4k", "3840"):
        target_long_side = 3840
    elif quality in ("8k", "7680"):
        target_long_side = 7680
    else:
        try:
            parsed_quality = int(quality)
            target_long_side = max(3840, min(parsed_quality, 7680))
        except ValueError:
            target_long_side = 7680

    ext = f".{fmt}"
    default_name = f"mermaid-diagram{ext}"
    filename = _sanitize_filename(custom_name, default_name, ext)

    try:
        image_bytes = asyncio.run(
            _render_mermaid_image(
                diagram,
                fmt=fmt,
                theme=theme,
                target_long_side=target_long_side,
            )
        )
    except Exception as exc:
        return jsonify({"error": f"Mermaid render failed: {exc}"}), 400

    token = str(uuid.uuid4())
    _downloads[token] = {
        "data": image_bytes,
        "filename": filename,
        "mimetype": "image/svg+xml" if fmt == "svg" else "image/png",
    }
    return jsonify({"token": token})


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
