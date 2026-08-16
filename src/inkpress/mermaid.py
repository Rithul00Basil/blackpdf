# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
High-Resolution Mermaid-to-Image Rendering Engine and Markdown Batch Extractor.
Supports 8K/4K/1080p/Raw PNG, Vector SVG, WebP, and single-page vector PDF with
themes, unlimited text preprocessing, SVG sanitization, and fault tolerance.
"""
from __future__ import annotations

import asyncio
import io
import json
import re
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any

from PIL import Image as PILImage
import fitz
from playwright.async_api import async_playwright

from inkpress.converter import secure_route_interceptor
from inkpress.exceptions import ValidationError, EngineError
from inkpress.mermaid_preprocessor import MermaidTextPreprocessor
from inkpress.mermaid_fault_tolerance import MermaidFaultToleranceEngine
from inkpress.svg_sanitizer import SvgSanitizer

QUALITY_PRESETS: Dict[str, Optional[int]] = {
    "16k": 15360,
    "8k": 7680,
    "4k": 3840,
    "2k": 1920,
    "1080p": 1920,
    "fhd": 1920,
    "720p": 1280,
    "hd": 1280,
    "raw": None,
    "1x": None,
}

INKPRESS_MERMAID_THEMES: Dict[str, Dict[str, Any]] = {
    "oled_pitch_black": {
        "id": "oled_pitch_black",
        "name": "OLED Pitch Black",
        "bg": "#000000",
        "mermaid_theme": "base",
        "curve": "basis",
        "themeVariables": {
            "darkMode": True,
            "background": "#000000",
            "fontFamily": "'JetBrains Mono', 'Fira Code', 'Inter', monospace, sans-serif",
            "fontSize": "14px",
            "primaryColor": "#0c0d12",
            "primaryTextColor": "#00f0ff",
            "primaryBorderColor": "#00f0ff",
            "secondaryColor": "#120a1c",
            "secondaryTextColor": "#ff007f",
            "secondaryBorderColor": "#ff007f",
            "mainBkg": "#0a0a0f",
            "nodeBorder": "#00f0ff",
            "nodeTextColor": "#ffffff",
            "lineColor": "#00f0ff",
            "textColor": "#e2e8f0",
            "edgeLabelBackground": "#000000",
            "clusterBkg": "#050508",
            "clusterBorder": "#1e293b",
            "titleColor": "#00f0ff",
        },
    },
    "tokyo_night": {
        "id": "tokyo_night",
        "name": "Tokyo Night & Cyberpunk",
        "bg": "#1a1b26",
        "mermaid_theme": "base",
        "curve": "basis",
        "themeVariables": {
            "darkMode": True,
            "background": "#1a1b26",
            "fontFamily": "'Space Grotesk', 'Inter', -apple-system, sans-serif",
            "fontSize": "14px",
            "primaryColor": "#24283b",
            "primaryTextColor": "#c0caf5",
            "primaryBorderColor": "#7aa2f7",
            "secondaryColor": "#292e42",
            "secondaryTextColor": "#bb9af7",
            "secondaryBorderColor": "#bb9af7",
            "mainBkg": "#1f2335",
            "nodeBorder": "#7aa2f7",
            "nodeTextColor": "#c0caf5",
            "lineColor": "#7aa2f7",
            "textColor": "#a9b1d6",
            "edgeLabelBackground": "#16161e",
        },
    },
    "dracula": {
        "id": "dracula",
        "name": "Dracula Pastel",
        "bg": "#282a36",
        "mermaid_theme": "base",
        "curve": "basis",
        "themeVariables": {
            "darkMode": True,
            "background": "#282a36",
            "fontFamily": "'JetBrains Mono', 'Fira Code', 'Inter', sans-serif",
            "fontSize": "14px",
            "primaryColor": "#44475a",
            "primaryTextColor": "#f8f8f2",
            "primaryBorderColor": "#bd93f9",
            "secondaryColor": "#383a59",
            "secondaryTextColor": "#ff79c6",
            "secondaryBorderColor": "#ff79c6",
            "mainBkg": "#44475a",
            "nodeBorder": "#bd93f9",
            "nodeTextColor": "#f8f8f2",
            "lineColor": "#bd93f9",
            "textColor": "#f8f8f2",
            "edgeLabelBackground": "#21222c",
        },
    },
    "nord": {
        "id": "nord",
        "name": "Nord Arctic Frost",
        "bg": "#2e3440",
        "mermaid_theme": "base",
        "curve": "basis",
        "themeVariables": {
            "darkMode": True,
            "background": "#2e3440",
            "fontFamily": "'Inter', 'Segoe UI', system-ui, sans-serif",
            "fontSize": "14px",
            "primaryColor": "#3b4252",
            "primaryTextColor": "#eceff4",
            "primaryBorderColor": "#88c0d0",
            "secondaryColor": "#434c5e",
            "secondaryTextColor": "#81a1c1",
            "secondaryBorderColor": "#81a1c1",
            "mainBkg": "#3b4252",
            "nodeBorder": "#88c0d0",
            "nodeTextColor": "#eceff4",
            "lineColor": "#88c0d0",
            "textColor": "#d8dee9",
            "edgeLabelBackground": "#2e3440",
        },
    },
    "obsidian": {
        "id": "obsidian",
        "name": "Obsidian Minimal Dark",
        "bg": "#111111",
        "mermaid_theme": "base",
        "curve": "linear",
        "themeVariables": {
            "darkMode": True,
            "background": "#111111",
            "fontFamily": "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "fontSize": "13.5px",
            "primaryColor": "#1c1c1e",
            "primaryTextColor": "#f4f4f5",
            "primaryBorderColor": "#3f3f46",
            "secondaryColor": "#27272a",
            "secondaryTextColor": "#e4e4e7",
            "secondaryBorderColor": "#52525b",
            "mainBkg": "#1c1c1e",
            "nodeBorder": "#3f3f46",
            "nodeTextColor": "#f4f4f5",
            "lineColor": "#71717a",
            "textColor": "#d4d4d8",
            "edgeLabelBackground": "#111111",
        },
    },
    "academic_light": {
        "id": "academic_light",
        "name": "Academic Clean Paper",
        "bg": "#ffffff",
        "mermaid_theme": "base",
        "curve": "stepAfter",
        "themeVariables": {
            "darkMode": False,
            "background": "#ffffff",
            "fontFamily": "'Computer Modern', 'Latin Modern Roman', 'Times New Roman', 'Inter', serif",
            "fontSize": "13.5px",
            "primaryColor": "#f8fafc",
            "primaryTextColor": "#09090b",
            "primaryBorderColor": "#18181b",
            "secondaryColor": "#f1f5f9",
            "secondaryTextColor": "#0f172a",
            "secondaryBorderColor": "#334155",
            "mainBkg": "#ffffff",
            "nodeBorder": "#18181b",
            "nodeTextColor": "#09090b",
            "lineColor": "#18181b",
            "textColor": "#09090b",
            "edgeLabelBackground": "#ffffff",
        },
    },
    "dark": {
        "id": "dark",
        "name": "Dark Classic",
        "bg": "#0d1117",
        "mermaid_theme": "dark",
        "curve": "basis",
        "themeVariables": {},
    },
    "light": {
        "id": "light",
        "name": "Light Classic",
        "bg": "#ffffff",
        "mermaid_theme": "default",
        "curve": "basis",
        "themeVariables": {},
    },
}

_MERMAID_BLOCK_REGEX = re.compile(
    r"(?:^|\n)(?P<heading>#{1,6}[^\n]+)?\s*(?:```|~~~)[ \t]*mermaid(?:[ \t]+[^\r\n]*)?\r?\n(?P<code>.*?)\r?\n(?:```|~~~)",
    re.IGNORECASE | re.DOTALL,
)


@dataclass
class MermaidDiagram:
    index: int
    source: str
    title: str = ""
    slug: str = ""
    line_number: int = 1


def slugify(text: str, default: str = "diagram") -> str:
    cleaned = re.sub(r"[^\w\s-]", "", text.lower())
    slug = re.sub(r"[-\s]+", "_", cleaned).strip("_")
    return slug or default


def extract_mermaid_title(source: str, preceding_heading: str = "") -> str:
    m_yaml = re.search(
        r"^---\s*\r?\n(?:.*\r?\n)*?title:\s*['\"]?([^'\"\r\n]+)['\"]?\s*\r?\n(?:.*\r?\n)*?---",
        source,
        re.IGNORECASE,
    )
    if m_yaml:
        return m_yaml.group(1).strip()

    m_dir = re.search(
        r"^\s*(?:%%\s*)?title(?:\s*:|\s+)\s*['\"]?([^'\"\r\n]+)['\"]?",
        source,
        re.IGNORECASE | re.MULTILINE,
    )
    if m_dir:
        return m_dir.group(1).strip()

    m_acc = re.search(
        r"^\s*accTitle:\s*['\"]?([^'\"\r\n]+)['\"]?",
        source,
        re.IGNORECASE | re.MULTILINE,
    )
    if m_acc:
        return m_acc.group(1).strip()

    if preceding_heading:
        clean_hd = re.sub(r"^[#\s\d\.\-\_]+", "", preceding_heading).strip()
        if clean_hd:
            return clean_hd

    return ""


def extract_mermaid_blocks(markdown_text: str) -> List[MermaidDiagram]:
    diagrams: List[MermaidDiagram] = []
    if not markdown_text:
        return diagrams

    for idx, match in enumerate(_MERMAID_BLOCK_REGEX.finditer(markdown_text), start=1):
        raw_code = match.group("code").strip("\r\n")
        if not raw_code.strip():
            continue
        heading = (match.group("heading") or "").strip()
        title = extract_mermaid_title(raw_code, heading)
        slug = slugify(title) if title else f"diagram_{idx:03d}"
        diagrams.append(
            MermaidDiagram(
                index=idx,
                source=raw_code,
                title=title or f"Diagram {idx}",
                slug=slug,
            )
        )
    return diagrams


def build_mermaid_html(
    diagram_source: str,
    theme_key: str = "oled_pitch_black",
    bg_color: Optional[str] = None,
    custom_css: str = "",
    padding: int = 32,
    curve: Optional[str] = None,
) -> str:
    theme_def = INKPRESS_MERMAID_THEMES.get(theme_key, INKPRESS_MERMAID_THEMES["oled_pitch_black"])
    resolved_bg = bg_color if bg_color is not None else theme_def["bg"]
    is_transparent = resolved_bg.lower() in ("transparent", "none", "rgba(0,0,0,0)")
    html_bg = "transparent" if is_transparent else resolved_bg
    resolved_curve = curve or theme_def.get("curve", "basis")

    config_dict = {
        "startOnLoad": False,
        "securityLevel": "strict",
        "theme": theme_def["mermaid_theme"],
        "themeVariables": theme_def["themeVariables"],
        "flowchart": {
            "curve": resolved_curve,
            "htmlLabels": True,
            "useMaxWidth": False,
            "padding": 16,
        },
        "sequence": {
            "useMaxWidth": False,
            "showSequenceNumbers": False,
        },
    }

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="
  default-src 'none';
  script-src 'unsafe-inline' https://cdn.jsdelivr.net;
  style-src 'unsafe-inline';
  img-src data:;
  font-src data:;
">
<script defer src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
<style>
html, body {{
  margin: 0;
  padding: 0;
  background: {html_bg};
  overflow: hidden;
}}
#frame {{
  display: inline-block;
  padding: {padding}px;
  background: {html_bg};
}}
#diagram {{
  display: inline-block;
}}
#diagram svg {{
  display: block;
  max-width: none;
  height: auto;
}}
.mermaid .node rect,
.mermaid .node polygon {{
  rx: 8px !important;
  ry: 8px !important;
}}
{custom_css}
</style>
</head>
<body>
<div id="frame"><div id="diagram" class="mermaid"></div></div>
<script>
window.__inkpressMermaidReady = false;
window.__inkpressMermaidError = "";
(async () => {{
  const host = document.getElementById("diagram");
  host.textContent = {json.dumps(diagram_source)};
  const waitFor = (pred, timeoutMs = 10000) => new Promise((resolve) => {{
    const start = Date.now();
    const tick = () => {{
      if (pred()) {{ resolve(true); return; }}
      if (Date.now() - start > timeoutMs) {{ resolve(false); return; }}
      setTimeout(tick, 20);
    }};
    tick();
  }});

  try {{
    await waitFor(() => !!window.mermaid, 8000);
    if (!window.mermaid) {{
      throw new Error("Mermaid runtime failed to load from CDN");
    }}
    window.mermaid.initialize({json.dumps(config_dict)});
    await window.mermaid.run({{ nodes: [host] }});
  }} catch (err) {{
    window.__inkpressMermaidError = String(err && err.message ? err.message : err);
  }} finally {{
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    window.__inkpressMermaidReady = true;
  }}
}})();
</script>
</body>
</html>"""


async def render_mermaid_async(
    source: str,
    fmt: str = "png",
    quality: str = "8k",
    theme: str = "oled_pitch_black",
    scale: Optional[float] = None,
    background: Optional[str] = None,
    custom_css: Optional[str] = None,
    padding: int = 32,
    curve: Optional[str] = None,
    timeout_ms: int = 30000,
) -> Tuple[bytes, str]:
    """Render a single Mermaid diagram asynchronously using Playwright with unlimited text and multi-format support."""
    if not source or not source.strip():
        raise ValidationError("Mermaid diagram source code cannot be empty.")

    # 1. Fault-tolerance auto-correction
    engine = MermaidFaultToleranceEngine()
    repair_result = engine.repair(source)
    cleaned_source = repair_result.repaired_code

    # 2. Unlimited text preprocessor (auto-wrapping long lines in nodes)
    processed_source = MermaidTextPreprocessor.process(cleaned_source)

    fmt = fmt.lower().strip(".")
    if fmt not in ("png", "svg", "pdf", "webp", "jpeg", "jpg"):
        fmt = "png"

    # Map legacy theme names
    theme_key = theme.lower().strip()
    if theme_key in ("dark", "black"):
        theme_key = "oled_pitch_black"
    elif theme_key in ("light", "white"):
        theme_key = "academic_light"
    elif theme_key not in INKPRESS_MERMAID_THEMES:
        theme_key = "oled_pitch_black"

    theme_def = INKPRESS_MERMAID_THEMES[theme_key]
    bg_color = background if background is not None else theme_def["bg"]
    is_transparent = bg_color.lower() in ("transparent", "none", "rgba(0,0,0,0)")

    # Resolve target dimensions
    target_long_side: Optional[int] = None
    if scale is None:
        q_clean = str(quality).lower().strip()
        if q_clean in QUALITY_PRESETS:
            target_long_side = QUALITY_PRESETS[q_clean]
        elif q_clean.isdigit():
            target_long_side = int(q_clean)
        else:
            target_long_side = QUALITY_PRESETS["8k"]

    html_content = build_mermaid_html(
        diagram_source=processed_source,
        theme_key=theme_key,
        bg_color=bg_color,
        custom_css=custom_css or "",
        padding=padding,
        curve=curve,
    )

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--disable-local-file-access"]
        )
        context = await browser.new_context(viewport={"width": 3840, "height": 2400})
        page = await context.new_page()
        await page.route("**/*", secure_route_interceptor)

        await page.set_content(html_content, wait_until="networkidle", timeout=timeout_ms)
        await page.wait_for_function("window.__inkpressMermaidReady === true", timeout=timeout_ms)

        error_msg = await page.evaluate("window.__inkpressMermaidError || ''")
        if error_msg:
            await context.close()
            await browser.close()
            raise EngineError(f"Mermaid parse error: {error_msg}")

        # Vector SVG export
        if fmt == "svg":
            svg_markup = await page.evaluate(
                """() => {
                    const svg = document.querySelector('#diagram svg');
                    if (!svg) return '';
                    const clone = svg.cloneNode(true);
                    clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
                    clone.setAttribute('xmlns:xlink', 'http://www.w3.org/1999/xlink');
                    return new XMLSerializer().serializeToString(clone);
                }"""
            )
            await context.close()
            await browser.close()
            if not svg_markup:
                raise EngineError("SVG node could not be extracted from DOM.")

            clean_svg = SvgSanitizer.sanitize(svg_markup)
            return clean_svg.encode("utf-8"), "image/svg+xml"

        # Measure dimensions
        metrics = await page.evaluate(
            """() => {
                const svg = document.querySelector('#diagram svg');
                if (!svg) return null;
                const r = svg.getBoundingClientRect();
                return { width: r.width || 1, height: r.height || 1 };
            }"""
        )
        if not metrics:
            await context.close()
            await browser.close()
            raise EngineError("Could not measure rendered diagram geometry.")

        width = max(float(metrics["width"]), 1.0)
        height = max(float(metrics["height"]), 1.0)

        # Calculate scale
        if scale is not None and scale > 0:
            effective_scale = scale
        elif target_long_side is not None:
            long_side = max(width, height)
            effective_scale = 1.0 if long_side >= target_long_side else (target_long_side / long_side)
        else:
            effective_scale = 1.0

        target_w = int(round(width * effective_scale))
        target_h = int(round(height * effective_scale))

        await page.evaluate(
            """(dims) => {
                const svg = document.querySelector('#diagram svg');
                if (svg) {
                    svg.style.width = `${dims.w}px`;
                    svg.style.height = `${dims.h}px`;
                }
            }""",
            {"w": target_w, "h": target_h},
        )

        vp_w = min(target_w + (padding * 2) + 64, 16384)
        vp_h = min(target_h + (padding * 2) + 64, 16384)
        await page.set_viewport_size({"width": vp_w, "height": vp_h})
        await page.wait_for_timeout(50)

        frame_handle = page.locator("#frame")
        png_bytes = await frame_handle.screenshot(
            type="png",
            omit_background=is_transparent,
        )

        await context.close()
        await browser.close()

        # Format conversions
        if fmt in ("png",):
            return png_bytes, "image/png"

        if fmt in ("webp",):
            img = PILImage.open(io.BytesIO(png_bytes))
            webp_buf = io.BytesIO()
            img.save(webp_buf, format="WEBP", lossless=True, quality=100)
            return webp_buf.getvalue(), "image/webp"

        if fmt in ("jpeg", "jpg"):
            img = PILImage.open(io.BytesIO(png_bytes))
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGB")
            jpg_buf = io.BytesIO()
            img.save(jpg_buf, format="JPEG", quality=95)
            return jpg_buf.getvalue(), "image/jpeg"

        if fmt == "pdf":
            img_doc = fitz.open(stream=png_bytes, filetype="png")
            pdf_bytes = img_doc.convert_to_pdf()
            return pdf_bytes, "application/pdf"

        return png_bytes, "image/png"


def render_mermaid(
    source: str,
    fmt: str = "png",
    quality: str = "8k",
    theme: str = "oled_pitch_black",
    scale: Optional[float] = None,
    background: Optional[str] = None,
    custom_css: Optional[str] = None,
    padding: int = 32,
    curve: Optional[str] = None,
) -> Tuple[bytes, str]:
    """Synchronous entry point for single Mermaid diagram rendering."""
    return asyncio.run(
        render_mermaid_async(
            source=source,
            fmt=fmt,
            quality=quality,
            theme=theme,
            scale=scale,
            background=background,
            custom_css=custom_css,
            padding=padding,
            curve=curve,
        )
    )


async def render_mermaid_batch_async(
    diagrams: List[MermaidDiagram],
    fmt: str = "png",
    quality: str = "8k",
    theme: str = "oled_pitch_black",
    background: Optional[str] = None,
    custom_css: Optional[str] = None,
) -> List[Tuple[MermaidDiagram, bytes, str]]:
    """Render multiple Mermaid diagrams with high throughput."""
    results: List[Tuple[MermaidDiagram, bytes, str]] = []
    for diag in diagrams:
        data, mime = await render_mermaid_async(
            source=diag.source,
            fmt=fmt,
            quality=quality,
            theme=theme,
            background=background,
            custom_css=custom_css,
        )
        results.append((diag, data, mime))
    return results


def extract_and_render_markdown_zip(
    markdown_text: str,
    fmt: str = "png",
    quality: str = "8k",
    theme: str = "oled_pitch_black",
    background: Optional[str] = None,
    custom_css: Optional[str] = None,
    prefix: str = "diagram_",
    include_raw: bool = False,
) -> Tuple[bytes, List[Dict[str, Any]]]:
    """Extract all Mermaid diagrams from Markdown text and package into a downloadable ZIP."""
    diagrams = extract_mermaid_blocks(markdown_text)
    if not diagrams:
        raise ValidationError("No Mermaid diagrams found in the provided Markdown text.")

    rendered = asyncio.run(
        render_mermaid_batch_async(
            diagrams=diagrams,
            fmt=fmt,
            quality=quality,
            theme=theme,
            background=background,
            custom_css=custom_css,
        )
    )

    zip_buffer = io.BytesIO()
    manifest: List[Dict[str, Any]] = []

    with zipfile.ZipFile(zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for diag, data, _ in rendered:
            ext = f".{fmt}"
            filename = f"{prefix}{diag.index:02d}_{diag.slug}{ext}"
            zf.writestr(filename, data)

            if include_raw:
                raw_name = f"{prefix}{diag.index:02d}_{diag.slug}.mmd"
                zf.writestr(raw_name, diag.source.encode("utf-8"))

            manifest.append(
                {
                    "index": diag.index,
                    "title": diag.title,
                    "filename": filename,
                    "format": fmt,
                    "size_bytes": len(data),
                }
            )

    return zip_buffer.getvalue(), manifest
