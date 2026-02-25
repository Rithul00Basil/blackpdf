#!/usr/bin/env python3
"""
BlackPDF — Dark-Mode Markdown to PDF Converter

Converts Markdown files into professionally formatted, dark-mode PDFs
using Playwright (headless Chromium), Python-Markdown, and Pygments.

Usage:
    python blackpdf.py input.md [-o output.pdf]
"""

import argparse
import asyncio
import sys
from pathlib import Path

import markdown
from playwright.async_api import async_playwright


# ── Markdown Extensions ─────────────────────────────────────────────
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


# ── HTML Template ────────────────────────────────────────────────────
HTML_TEMPLATE = """\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
{css}
  </style>
</head>
<body>
{body}
</body>
</html>
"""


def convert_md_to_html(md_text: str) -> str:
    """Convert Markdown text to an HTML string."""
    md = markdown.Markdown(
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
        output_format="html5",
    )
    return md.convert(md_text)


def build_full_html(body_html: str, title: str, css: str) -> str:
    """Wrap the converted HTML body in a full HTML document with embedded CSS."""
    return HTML_TEMPLATE.format(title=title, body=body_html, css=css)


async def render_pdf(html_string: str, output_path: Path) -> int:
    """Render the HTML string to a PDF file using Playwright. Returns the file size."""
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.set_content(html_string, wait_until="networkidle")
        await page.pdf(
            path=str(output_path),
            format="A4",
            print_background=True,          # critical for dark background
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


def main():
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

    # ── Resolve paths ────────────────────────────────────────────────
    input_path: Path = args.input.resolve()
    if not input_path.exists():
        print(f"✗ Input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    if not input_path.suffix.lower() == ".md":
        print(f"⚠ Warning: Input file does not have .md extension: {input_path.name}", file=sys.stderr)

    output_path: Path = (args.output or input_path.with_suffix(".pdf")).resolve()

    script_dir = Path(__file__).resolve().parent
    css_path: Path = (args.style or script_dir / "style.css").resolve()
    if not css_path.exists():
        print(f"✗ Stylesheet not found: {css_path}", file=sys.stderr)
        sys.exit(1)

    # ── Convert ──────────────────────────────────────────────────────
    print(f"  ┌─ BlackPDF ─────────────────────────────────────────┐")
    print(f"  │  Input :  {input_path.name:<40} │")
    print(f"  │  Output:  {output_path.name:<40} │")
    print(f"  │  Style :  {css_path.name:<40} │")
    print(f"  └───────────────────────────────────────────────────────┘")
    print()

    md_text = input_path.read_text(encoding="utf-8")
    title = input_path.stem.replace("-", " ").replace("_", " ").title()

    css_text = css_path.read_text(encoding="utf-8")

    print("  → Parsing Markdown...")
    body_html = convert_md_to_html(md_text)

    print("  → Building HTML document...")
    full_html = build_full_html(body_html, title, css_text)

    print("  → Rendering PDF (Chromium)...")
    file_size = asyncio.run(render_pdf(full_html, output_path))

    size_display = (
        f"{file_size / 1024:.1f} KB"
        if file_size < 1_048_576
        else f"{file_size / 1_048_576:.2f} MB"
    )
    print()
    print(f"  ✓ PDF generated successfully!")
    print(f"    → {output_path}")
    print(f"    → {size_display}")


if __name__ == "__main__":
    main()
