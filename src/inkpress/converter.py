# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Core PDF rendering and compilation engine using Playwright (Chromium) and Pandoc/LaTeX.
"""
from __future__ import annotations

import asyncio
import ipaddress
import os
import shutil
import subprocess
import tempfile
import urllib.parse
from html import escape
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, Route, Request

from inkpress.parsers import MarkdownPipeline

PREFERRED_HINDI_FONTS = (
    ("Nirmala UI", ("nirmala",)),
    ("Mangal", ("mangal",)),
    ("Noto Sans Devanagari", ("notosansdevanagari", "noto sans devanagari")),
)

WINDOWS_BINARY_FALLBACKS = {
    "pandoc": (r"C:\Program Files\Pandoc\pandoc.exe",),
    "xelatex": (
        r"C:\Program Files\MiKTeX\miktex\bin\x64\xelatex.exe",
        r"C:\texlive\2025\bin\windows\xelatex.exe",
        r"C:\texlive\2024\bin\windows\xelatex.exe",
    ),
    "lualatex": (
        r"C:\Program Files\MiKTeX\miktex\bin\x64\lualatex.exe",
        r"C:\texlive\2025\bin\windows\lualatex.exe",
        r"C:\texlive\2024\bin\windows\lualatex.exe",
    ),
}

BLOCKED_IP_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]

ALLOWED_SCHEMES = {"http", "https", "data", "file"}


async def secure_route_interceptor(route: Route, request: Request) -> None:
    """Security interceptor blocking SSRF to internal networks during PDF render."""
    url = request.url
    parsed = urllib.parse.urlparse(url)

    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        await route.abort("blockedbyclient")
        return

    if parsed.scheme.lower() in ("data", "file"):
        await route.continue_()
        return

    hostname = parsed.hostname
    if not hostname:
        await route.abort("blockedbyclient")
        return

    try:
        ip = ipaddress.ip_address(hostname)
        for net in BLOCKED_IP_NETWORKS:
            if ip in net:
                await route.abort("blockedbyclient")
                return
    except ValueError:
        if hostname.lower() in ("localhost", "localhost.localdomain", "broadcasthost"):
            await route.abort("blockedbyclient")
            return

    await route.continue_()


def find_binary(command: str) -> str | None:
    """Locate CLI executable on PATH or via known fallback directories."""
    resolved = shutil.which(command)
    if resolved:
        return resolved

    for candidate in WINDOWS_BINARY_FALLBACKS.get(command, ()):
        if Path(candidate).exists():
            return candidate
    return None


def detect_hindi_font() -> str | None:
    """Detect available Devanagari font."""
    windows_dir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    fonts_dir = windows_dir / "Fonts"
    if not fonts_dir.exists():
        return None

    font_files = [path.name.lower() for path in fonts_dir.iterdir() if path.is_file()]
    for family, markers in PREFERRED_HINDI_FONTS:
        for marker in markers:
            if any(marker in file_name for file_name in font_files):
                return family
    return None


def resolve_hindi_font(requested_font: str | None) -> str:
    if requested_font:
        return requested_font
    return detect_hindi_font() or "Nirmala UI"


CLIENT_RENDER_BOOTSTRAP = """\
<script>
window.__inkpressRenderReady = false;
window.__inkpressMermaidExpected = 0;
window.__inkpressMermaidRendered = 0;
window.__inkpressMermaidError = "";

(async () => {
  const MATH_DELIMITERS = [
    { left: "$$", right: "$$", display: true },
    { left: "$", right: "$", display: false },
    { left: "\\\\(", right: "\\\\)", display: false },
    { left: "\\\\[", right: "\\\\]", display: true }
  ];

  const waitFor = (predicate, timeoutMs = 8000) =>
    new Promise((resolve) => {
      const start = Date.now();
      const tick = () => {
        if (predicate()) { resolve(true); return; }
        if (Date.now() - start > timeoutMs) { resolve(false); return; }
        setTimeout(tick, 20);
      };
      tick();
    });

  const renderMath = async () => {
    if (typeof window.renderMathInElement === "function") {
      try {
        window.renderMathInElement(document.body, {
          delimiters: MATH_DELIMITERS,
          throwOnError: false
        });
      } catch (err) {
        console.warn("KaTeX render error:", err);
      }
    }
  };

  const renderMermaid = async () => {
    const sourceBlocks = [];
    const seen = new Set();
    document.querySelectorAll("pre code.language-mermaid").forEach((code) => {
      const pre = code.closest("pre") || code;
      if (seen.has(pre)) return;
      seen.add(pre);
      const src = (code.textContent || "").trim();
      if (src) sourceBlocks.push({ source: src, node: pre });
    });

    window.__inkpressMermaidExpected = sourceBlocks.length;
    if (!sourceBlocks.length) {
      window.__inkpressMermaidRendered = 0;
      return;
    }

    await waitFor(() => !!window.mermaid, 6000);
    if (window.mermaid) {
      window.mermaid.initialize({
        startOnLoad: false,
        securityLevel: "strict",
        theme: "__MERMAID_THEME__"
      });

      const nodes = sourceBlocks.map((item, idx) => {
        const host = document.createElement("div");
        host.className = "mermaid";
        host.setAttribute("data-mermaid-block", String(idx));
        host.textContent = item.source;
        item.node.replaceWith(host);
        return host;
      });

      try {
        await window.mermaid.run({ nodes });
      } catch (err) {
        try {
          await window.mermaid.run({ querySelector: ".mermaid" });
        } catch (e) {}
      }
    }
    window.__inkpressMermaidRendered = document.querySelectorAll(".mermaid svg").length;
  };

  try {
    await renderMath();
    await renderMermaid();
  } catch (err) {
    console.error("Inkpress bootstrap error:", err);
  } finally {
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    window.__inkpressRenderReady = true;
  }
})();
</script>
"""

HTML_SHELL = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.css">
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/katex.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.9/dist/contrib/auto-render.min.js"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
  <style>
{css}
  </style>
</head>
<body>
{body}
{bootstrap}
</body>
</html>
"""


async def render_html_to_pdf_playwright(
    html: str,
    output_path: Optional[Path] = None,
    page_size: str = "A4",
    margin_top: str = "15mm",
    margin_bottom: str = "15mm",
    margin_left: str = "15mm",
    margin_right: str = "15mm",
    display_page_numbers: bool = True,
) -> bytes:
    """Render HTML string to PDF bytes using headless Chromium."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
            ]
        )
        context = await browser.new_context()
        page = await context.new_page()
        await page.route("**/*", secure_route_interceptor)

        await page.set_content(html, wait_until="networkidle", timeout=30000)

        try:
            await page.wait_for_function(
                "window.__inkpressRenderReady === true && "
                "(window.__inkpressMermaidExpected || 0) <= (window.__inkpressMermaidRendered || 0)",
                timeout=15000,
            )
        except Exception:
            await page.wait_for_timeout(1000)

        footer_tpl = (
            '<div style="width:100%;text-align:center;font-size:8pt;color:#666;font-family:Inter,sans-serif;">'
            '<span class="pageNumber"></span> / <span class="totalPages"></span>'
            '</div>'
        ) if display_page_numbers else '<span></span>'

        pdf_bytes = await page.pdf(
            path=str(output_path) if output_path else None,
            format=page_size,
            print_background=True,
            margin={
                "top": margin_top,
                "bottom": margin_bottom,
                "left": margin_left,
                "right": margin_right,
            },
            display_header_footer=display_page_numbers,
            header_template='<span></span>',
            footer_template=footer_tpl,
        )
        await context.close()
        await browser.close()
        return pdf_bytes


def convert_markdown_to_pdf(
    input_path: Path,
    output_path: Path,
    theme: str = "black",
    custom_css_path: Optional[Path] = None,
    renderer: str = "chromium",
    pdf_engine: str = "xelatex",
    mainfont: Optional[str] = None,
    language: str = "hi",
) -> int:
    """Convert a Markdown file to PDF and return the generated byte size."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    md_text = input_path.read_text(encoding="utf-8")
    title = input_path.stem.replace("-", " ").replace("_", " ").title()

    if renderer.lower() == "pandoc":
        return render_pdf_with_pandoc(
            input_path=input_path,
            output_path=output_path,
            pdf_engine=pdf_engine,
            mainfont=resolve_hindi_font(mainfont),
            language=language,
            script_dir=input_path.parent,
        )

    # Chromium Renderer
    script_dir = Path(__file__).resolve().parent.parent.parent
    if custom_css_path and custom_css_path.exists():
        css_text = custom_css_path.read_text(encoding="utf-8")
    elif theme.lower() == "white":
        css_file = script_dir / "static" / "pdf-white.css"
        css_text = css_file.read_text(encoding="utf-8") if css_file.exists() else ""
    else:
        css_file = script_dir / "static" / "pdf.css"
        css_text = css_file.read_text(encoding="utf-8") if css_file.exists() else ""

    body_html = MarkdownPipeline.convert(md_text, theme=theme)
    mermaid_theme = "default" if theme.lower() == "white" else "dark"
    bootstrap = CLIENT_RENDER_BOOTSTRAP.replace("__MERMAID_THEME__", mermaid_theme)

    full_html = HTML_SHELL.format(
        title=title,
        body=body_html,
        css=css_text,
        bootstrap=bootstrap,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_bytes = asyncio.run(
        render_html_to_pdf_playwright(
            html=full_html,
            output_path=output_path,
            page_size="A4",
            display_page_numbers=True,
        )
    )
    return len(pdf_bytes)


def render_pdf_with_pandoc(
    input_path: Path,
    output_path: Path,
    pdf_engine: str,
    mainfont: str,
    language: str,
    script_dir: Path,
) -> int:
    """Render Markdown to PDF using Pandoc + XeLaTeX."""
    pandoc = find_binary("pandoc")
    if not pandoc:
        raise RuntimeError("Pandoc is required but was not found.")

    engine_binary = find_binary(pdf_engine)
    if not engine_binary:
        raise RuntimeError(f"{pdf_engine} is required but was not found.")

    template_file = script_dir / "templates" / "pandoc-hindi-header.tex"
    if not template_file.exists():
        template_file = Path("templates/pandoc-hindi-header.tex")

    header_text = template_file.read_text(encoding="utf-8").replace("__INKPRESS_HINDI_FONT__", mainfont)

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix="-inkpress-hindi-header.tex",
        delete=False,
    ) as hf:
        hf.write(header_text)
        header_tmp = Path(hf.name)

    command = [
        pandoc,
        str(input_path),
        "--from", "markdown",
        "--to", "pdf",
        "--standalone",
        "--output", str(output_path),
        "--pdf-engine", engine_binary,
        "--include-in-header", str(header_tmp),
        "-V", f"mainfont={mainfont}",
        "-V", f"sansfont={mainfont}",
        "-V", f"monofont={mainfont}",
        "-V", f"lang={language}",
    ]

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
    finally:
        header_tmp.unlink(missing_ok=True)

    if completed.returncode != 0:
        raise RuntimeError(f"Pandoc failure:\n{completed.stderr.strip() or completed.stdout.strip()}")

    return output_path.stat().st_size
