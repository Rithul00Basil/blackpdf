#!/usr/bin/env python3
"""
BlackPDF - Dark-Mode Markdown to PDF Converter

Converts Markdown files into professionally formatted, dark-mode PDFs
using Playwright (headless Chromium), Python-Markdown, and Pygments.

Usage:
    python blackpdf.py input.md [-o output.pdf]
"""

import argparse
import asyncio
import re
import sys
from html import escape
from pathlib import Path

import markdown
from playwright.async_api import async_playwright


# -- Markdown Extensions -------------------------------------------------
MARKDOWN_EXTENSIONS = [
    "extra",         # tables, fenced_code, footnotes, attr_list, etc.
    "codehilite",    # Pygments syntax highlighting
    "toc",           # table-of-contents anchors
    "smarty",        # smart quotes and dashes
    "sane_lists",    # better list handling
]

MARKDOWN_EXTENSION_CONFIGS = {
    "codehilite": {
        "noclasses": True,       # inline styles (no external CSS needed for highlights)
        "pygments_style": "monokai",
        "linenums": False,
        "guess_lang": True,
    },
    "toc": {
        "permalink": False,
    },
}


# -- Mermaid and admonition parsing -------------------------------------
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


# -- HTML template -------------------------------------------------------
HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
{head_extras}
  <style>
{css}
  </style>
</head>
<body>
{body}
{render_bootstrap}
</body>
</html>
"""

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
  const waitFor = (predicate, timeoutMs = 12000) =>
    new Promise((resolve, reject) => {
      const start = Date.now();
      const tick = () => {
        if (predicate()) {
          resolve(true);
          return;
        }
        if (Date.now() - start > timeoutMs) {
          reject(new Error("Timed out waiting for Mermaid"));
          return;
        }
        setTimeout(tick, 25);
      };
      tick();
    });

  const renderMermaid = async () => {
    const mermaidKeyword = /^(?:flowchart|graph|sequenceDiagram|classDiagram|stateDiagram(?:-v2)?|erDiagram|journey|gantt|pie|mindmap|timeline|gitGraph|quadrantChart|xychart(?:-beta)?|requirementDiagram|C4Context|C4Container|C4Component|C4Dynamic|C4Deployment)\\b/i;
    const mermaidHeaderLine = /^\\s*mermaid(?:\\s+[^\\n]*)?\\s*\\n/i;
    const normalizeMermaidSource = (source) =>
      (source || "").replace(/\\r\\n/g, "\\n").replace(mermaidHeaderLine, "").trim();
    const sourceBlocks = [];
    const seenNodes = new Set();

    Array.from(document.querySelectorAll("pre code.language-mermaid")).forEach((code) => {
      const pre = code.closest("pre");
      const node = pre || code;
      if (seenNodes.has(node)) return;
      seenNodes.add(node);
      const source = normalizeMermaidSource(code.textContent || "");
      if (!source) return;
      sourceBlocks.push({ source, node });
    });

    Array.from(document.querySelectorAll(".codehilite")).forEach((wrapper) => {
      const code = wrapper.querySelector("pre code");
      if (!code) return;
      const source = normalizeMermaidSource(code.textContent || "");
      if (!mermaidKeyword.test(source.trimStart())) return;
      if (seenNodes.has(wrapper)) return;
      seenNodes.add(wrapper);
      sourceBlocks.push({ source, node: wrapper });
    });

    window.__blackpdfMermaidExpected = sourceBlocks.length;
    if (!sourceBlocks.length) {
      window.__blackpdfMermaidRendered = 0;
      return;
    }

    await waitFor(() => !!window.mermaid, 10000);
    window.mermaid.initialize({ startOnLoad: false, securityLevel: "loose", theme: "dark" });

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
      await window.mermaid.run({ querySelector: ".mermaid" });
      console.warn("Mermaid.run(nodes) fallback path used:", firstError);
    }

    window.__blackpdfMermaidRendered = document.querySelectorAll(".mermaid svg").length;
  };

  try {
    await renderMermaid();
  } catch (err) {
    window.__blackpdfMermaidError = String(err);
    console.error("BlackPDF Mermaid render failed:", err);
  } finally {
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    window.__blackpdfRenderReady = true;
  }
})();
</script>
"""


def convert_md_to_html(md_text: str) -> str:
    """Convert Markdown text to an HTML string."""
    md_text = _protect_mermaid(md_text)
    md = markdown.Markdown(
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
        output_format="html5",
    )
    html = md.convert(md_text)
    html = _restore_mermaid(html)
    return _transform_admonitions(html)


def build_full_html(body_html: str, title: str, css: str) -> str:
    """Wrap converted HTML body in a full HTML document with embedded CSS."""
    return HTML_TEMPLATE.format(
        title=title,
        body=body_html,
        css=css,
        head_extras=MERMAID_CDN,
        render_bootstrap=CLIENT_RENDER_BOOTSTRAP,
    )


async def render_pdf(html_string: str, output_path: Path) -> int:
    """Render HTML to PDF using Playwright. Returns output file size in bytes."""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html_string, wait_until="networkidle")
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

        await page.pdf(
            path=str(output_path),
            format="A4",
            print_background=True,
            margin={
                "top": "0",
                "bottom": "0.8cm",
                "left": "0",
                "right": "0",
            },
            display_header_footer=True,
            header_template='<span></span>',
            footer_template=(
                '<div style="width:100%;text-align:center;'
                'font-size:9px;color:#555555;font-family:Inter,sans-serif;'
                'padding-bottom:4px;">'
                '<span class="pageNumber"></span>'
                '</div>'
            ),
        )
        await browser.close()

    return output_path.stat().st_size


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="blackpdf",
        description="Convert Markdown to a dark-mode PDF.",
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Path to the input Markdown (.md) file",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Path for the output PDF (default: same name as input with .pdf extension)",
    )
    parser.add_argument(
        "-s", "--style",
        type=Path,
        default=None,
        help="Path to a custom CSS stylesheet (default: style.css next to this script)",
    )
    args = parser.parse_args()

    input_path: Path = args.input.resolve()
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    if input_path.suffix.lower() != ".md":
        print(f"Warning: input file does not have .md extension: {input_path.name}", file=sys.stderr)

    output_path: Path = (args.output or input_path.with_suffix(".pdf")).resolve()

    script_dir = Path(__file__).resolve().parent
    css_path: Path = (args.style or script_dir / "style.css").resolve()
    if not css_path.exists():
        print(f"Error: stylesheet not found: {css_path}", file=sys.stderr)
        sys.exit(1)

    print("BlackPDF")
    print(f"  Input : {input_path.name}")
    print(f"  Output: {output_path.name}")
    print(f"  Style : {css_path.name}")

    md_text = input_path.read_text(encoding="utf-8")
    title = input_path.stem.replace("-", " ").replace("_", " ").title()
    css_text = css_path.read_text(encoding="utf-8")

    print("  -> Parsing Markdown...")
    body_html = convert_md_to_html(md_text)

    print("  -> Building HTML document...")
    full_html = build_full_html(body_html, title, css_text)

    print("  -> Rendering PDF (Chromium)...")
    file_size = asyncio.run(render_pdf(full_html, output_path))

    size_display = (
        f"{file_size / 1024:.1f} KB"
        if file_size < 1_048_576
        else f"{file_size / 1_048_576:.2f} MB"
    )
    print("\nPDF generated successfully")
    print(f"  -> {output_path}")
    print(f"  -> {size_display}")


if __name__ == "__main__":
    main()
