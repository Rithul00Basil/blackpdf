# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Inkpress CLI entry point.

Usage:
    inkpress                             # Starts local server & opens browser
    inkpress init                        # Initializes environment and Playwright Chromium
    inkpress serve                       # Starts the Inkpress web server
    inkpress input.md [-o output.pdf]    # Converts Markdown to dark/light PDF
    inkpress mermaid input.mmd [-o out.png] [--quality 8k] [--theme oled_pitch_black]
    inkpress extract-diagrams doc.md [-o ./diagrams/] [--format png/svg/pdf/webp]
    inkpress video input.mmd [-o out.mp4] [--direction left-to-right] [--speed 1x]
    inkpress img2pdf <folder>            # Combines image folder into a PDF
    inkpress pdf2img <file.pdf>          # Extracts PDF pages into images ZIP
"""
from __future__ import annotations

import argparse
import asyncio
import re
import subprocess
import sys
from pathlib import Path

from inkpress.converter import convert_markdown_to_pdf
from inkpress.images import extract_pdf_to_images
from inkpress.mermaid import (
    render_mermaid,
    extract_mermaid_blocks,
    extract_and_render_markdown_zip,
)
from inkpress.video import (
    VideoConfig,
    MermaidVideoRenderer,
)


def setup_environment() -> None:
    """Initialize Inkpress environment and install Playwright Chromium browser."""
    print()
    print("  +-- Inkpress Setup & Initialization --------------------+")
    print("  |   Verifying environment & downloading Playwright engine|")
    print("  +-------------------------------------------------------+")
    print()

    print("[1/2] Checking Python environment and dependencies...")
    try:
        import playwright
        import fitz
        import PIL
        import markdown
        import pygments
        import flask
        import waitress
        print("      [+] Core Python libraries loaded successfully.")
    except ImportError as e:
        print(f"      [!] Missing dependency: {e}")
        print("      Installing missing dependencies...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-e", "."], check=False)

    print("[2/2] Installing Playwright Chromium headless engine...")
    res = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=False)
    if res.returncode == 0:
        print("\n[+] Inkpress is fully initialized and ready to use!")
        print("Run 'inkpress' to launch the server or 'inkpress <file.md>' to convert documents.\n")
    else:
        print("\n[!] Warning: Playwright install returned non-zero code. Trying with system fallbacks...\n")


def run_server() -> None:
    """Launch the Inkpress server and open browser."""
    from inkpress.server import main as server_main
    server_main(open_browser=True)


def handle_mermaid_command(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="inkpress mermaid",
        description="Render Mermaid diagrams to 8K/4K/1080p PNG, SVG, PDF, or WebP with unlimited text.",
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to Mermaid (.mmd) file, inline diagram string, or '-' for stdin.",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Output image path (default: <input_stem>.<fmt> or mermaid-diagram.<fmt>)",
    )
    parser.add_argument(
        "-f", "--format",
        choices=("png", "svg", "pdf", "webp", "jpeg", "jpg"),
        default=None,
        help="Export format (default: deduced from output filename or 'png')",
    )
    parser.add_argument(
        "-q", "--quality",
        default="8k",
        help="Quality preset: 16k, 8k, 4k, 1080p, 720p, raw (default: 8k)",
    )
    parser.add_argument(
        "-t", "--theme",
        default="oled_pitch_black",
        help="Diagram theme: oled_pitch_black, tokyo_night, dracula, nord, obsidian, academic_light",
    )
    parser.add_argument(
        "-s", "--scale",
        type=float,
        default=None,
        help="Explicit zoom scale factor override (e.g. 2.0, 4.0)",
    )
    parser.add_argument(
        "-bg", "--background",
        type=str,
        default=None,
        help="Canvas background color (e.g. '#000000', '#ffffff', 'transparent')",
    )
    parser.add_argument(
        "--css", "--custom-css",
        dest="custom_css",
        type=str,
        default=None,
        help="Path to custom CSS file or inline CSS string",
    )
    parser.add_argument(
        "-p", "--padding",
        type=int,
        default=32,
        help="Canvas padding in pixels (default: 32)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress non-error console output",
    )

    args = parser.parse_args(argv)

    if args.input == "-":
        source = sys.stdin.read()
        default_stem = "mermaid-diagram"
    else:
        in_path = Path(args.input)
        if in_path.is_file():
            source = in_path.read_text(encoding="utf-8")
            default_stem = in_path.stem
        else:
            source = args.input
            default_stem = "mermaid-diagram"

    if not source.strip():
        print("Error: Empty Mermaid source provided.", file=sys.stderr)
        sys.exit(1)

    fmt = args.format
    if not fmt:
        if args.output and args.output.suffix:
            ext = args.output.suffix.lstrip(".").lower()
            fmt = ext if ext in ("png", "svg", "pdf", "webp", "jpeg", "jpg") else "png"
        else:
            fmt = "png"

    output_path = args.output or Path(f"{default_stem}.{fmt}")
    output_path = output_path.resolve()

    css_content = None
    if args.custom_css:
        css_path = Path(args.custom_css)
        if css_path.is_file():
            css_content = css_path.read_text(encoding="utf-8")
        else:
            css_content = args.custom_css

    if not args.quiet:
        print("Inkpress Mermaid 8K Compiler")
        print(f"  Format : {fmt.upper()}")
        print(f"  Quality: {args.quality}")
        print(f"  Theme  : {args.theme}")
        print(f"  Output : {output_path.name}")

    try:
        data, _ = render_mermaid(
            source=source,
            fmt=fmt,
            quality=args.quality,
            theme=args.theme,
            scale=args.scale,
            background=args.background,
            custom_css=css_content,
            padding=args.padding,
        )
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(data)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if not args.quiet:
        size_kb = len(data) / 1024
        print(f"[+] Exported diagram to: {output_path} ({size_kb:.1f} KB)\n")


def handle_extract_diagrams_command(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="inkpress extract-diagrams",
        description="Extract and render all Mermaid diagrams from a Markdown file.",
    )
    parser.add_argument(
        "document",
        type=Path,
        help="Path to Markdown (.md) document, or '-' for stdin.",
    )
    parser.add_argument(
        "-o", "--output", "--output-dir",
        dest="output",
        type=Path,
        default=None,
        help="Target output directory or .zip file path (default: ./diagrams/)",
    )
    parser.add_argument(
        "-f", "--format",
        choices=("png", "svg", "pdf", "webp"),
        default="png",
        help="Export format (default: png)",
    )
    parser.add_argument(
        "-q", "--quality",
        default="8k",
        help="Quality preset: 8k, 4k, 1080p, raw (default: 8k)",
    )
    parser.add_argument(
        "-t", "--theme",
        default="oled_pitch_black",
        help="Diagram theme: oled_pitch_black, tokyo_night, dracula, nord, obsidian, academic_light",
    )
    parser.add_argument(
        "-bg", "--background",
        type=str,
        default=None,
        help="Canvas background color override or 'transparent'",
    )
    parser.add_argument(
        "--prefix",
        type=str,
        default="diagram_",
        help="Prefix for extracted diagram filenames (default: 'diagram_')",
    )
    parser.add_argument(
        "--raw-only",
        action="store_true",
        help="Extract raw .mmd files only without rasterizing images",
    )
    parser.add_argument(
        "--both",
        action="store_true",
        help="Extract both rendered images and raw .mmd files",
    )
    parser.add_argument(
        "--zip", "-z",
        action="store_true",
        help="Package all extracted diagrams into a single .zip archive",
    )

    args = parser.parse_args(argv)

    if str(args.document) == "-":
        md_text = sys.stdin.read()
        doc_stem = "document"
    else:
        doc_path = args.document.resolve()
        if not doc_path.is_file():
            print(f"Error: Markdown file not found: {doc_path}", file=sys.stderr)
            sys.exit(1)
        md_text = doc_path.read_text(encoding="utf-8")
        doc_stem = doc_path.stem

    diagrams = extract_mermaid_blocks(md_text)
    if not diagrams:
        print(f"No Mermaid code blocks found in {args.document}.", file=sys.stderr)
        sys.exit(0)

    print(f"Found {len(diagrams)} Mermaid diagram(s) in {args.document}.")

    if args.raw_only:
        out_dir = (args.output or Path(f"./{doc_stem}_diagrams")).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        for diag in diagrams:
            out_file = out_dir / f"{args.prefix}{diag.index:02d}_{diag.slug}.mmd"
            out_file.write_text(diag.source, encoding="utf-8")
            print(f"  [+] Extracted: {out_file.name}")
        print(f"\n[+] Extracted {len(diagrams)} raw diagram(s) to: {out_dir}")
        return

    is_zip = args.zip or (args.output and args.output.suffix.lower() == ".zip")
    if is_zip:
        zip_path = (args.output or Path(f"{doc_stem}-diagrams.zip")).resolve()
        if zip_path.suffix.lower() != ".zip":
            zip_path = zip_path.with_suffix(".zip")

        print(f"Rendering {len(diagrams)} diagram(s) to ZIP ({args.format.upper()}, {args.quality})...")
        try:
            zip_bytes, manifest = extract_and_render_markdown_zip(
                markdown_text=md_text,
                fmt=args.format,
                quality=args.quality,
                theme=args.theme,
                background=args.background,
                prefix=args.prefix,
                include_raw=args.both,
            )
            zip_path.parent.mkdir(parents=True, exist_ok=True)
            zip_path.write_bytes(zip_bytes)
            print(f"[+] Saved {len(manifest)} diagram(s) into archive: {zip_path} ({len(zip_bytes)/1024:.1f} KB)")
        except Exception as exc:
            print(f"Error during batch rendering: {exc}", file=sys.stderr)
            sys.exit(1)
        return

    out_dir = (args.output or Path(f"./{doc_stem}_diagrams")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Rendering {len(diagrams)} diagram(s) to directory: {out_dir}")
    for diag in diagrams:
        print(f"  -> Rendering [{diag.index}/{len(diagrams)}] {diag.title}...")
        try:
            data, _ = render_mermaid(
                source=diag.source,
                fmt=args.format,
                quality=args.quality,
                theme=args.theme,
                background=args.background,
            )
            img_file = out_dir / f"{args.prefix}{diag.index:02d}_{diag.slug}.{args.format}"
            img_file.write_bytes(data)
            if args.both:
                raw_file = out_dir / f"{args.prefix}{diag.index:02d}_{diag.slug}.mmd"
                raw_file.write_text(diag.source, encoding="utf-8")
        except Exception as exc:
            print(f"     [!] Failed to render {diag.title}: {exc}", file=sys.stderr)

    print(f"\n[+] Batch extraction complete. Diagrams saved to: {out_dir}\n")


def handle_video_command(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="inkpress video",
        description="Convert Mermaid diagrams into animated MP4, WebM, or GIF videos.",
    )
    parser.add_argument("input", type=Path, help="Input Mermaid (.mmd, .mermaid, or .md) file")
    parser.add_argument("-o", "--output", type=Path, default=None, help="Output video file path")
    parser.add_argument(
        "-d", "--direction",
        choices=("left-to-right", "right-to-left", "top-to-bottom", "bottom-to-top", "ken_burns", "node_walkthrough", "radial", "topological"),
        default="left-to-right",
        help="Camera & animation direction (default: left-to-right)",
    )
    parser.add_argument(
        "-s", "--speed",
        type=str,
        default="1x",
        help="Animation speed multiplier: 0.5x, 1x, 1.5x, 2x (default: 1x)",
    )
    parser.add_argument(
        "-f", "--fps",
        type=int,
        choices=(24, 30, 60, 120),
        default=60,
        help="Video frame rate (default: 60)",
    )
    parser.add_argument(
        "-q", "--quality",
        choices=("4k", "1080p", "720p"),
        default="4k",
        help="Video resolution quality (default: 4k)",
    )
    parser.add_argument(
        "-a", "--aspect",
        choices=("16:9", "9:16", "1:1", "4:3"),
        default="16:9",
        help="Target aspect ratio: 16:9 landscape, 9:16 mobile portrait, 1:1 square (default: 16:9)",
    )
    parser.add_argument(
        "--format",
        choices=("mp4", "gif", "webm"),
        default=None,
        help="Output format override (default inferred from output extension or mp4)",
    )
    parser.add_argument(
        "--theme",
        default="oled_pitch_black",
        help="Visual theme (default: oled_pitch_black)",
    )
    parser.add_argument(
        "-t", "--duration",
        type=float,
        default=None,
        help="Custom total duration in seconds",
    )
    parser.add_argument(
        "--hold",
        type=float,
        default=2.0,
        help="Hold duration in seconds on final completed frame (default: 2.0s)",
    )
    parser.add_argument(
        "--codec",
        choices=("auto", "nvenc", "libx264", "videotoolbox", "qsv"),
        default="auto",
        help="Video encoder backend (default: auto)",
    )

    args = parser.parse_args(argv)

    input_path = args.input.resolve()
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    raw_text = input_path.read_text(encoding="utf-8").strip()

    mermaid_code = raw_text
    match = re.search(r"```(?:mermaid)?\s*([\s\S]+?)```", raw_text, re.IGNORECASE)
    if match:
        mermaid_code = match.group(1).strip()

    fmt = args.format
    if not fmt:
        if args.output:
            fmt = args.output.suffix.lstrip(".").lower()
        else:
            fmt = "mp4"

    if fmt not in ("mp4", "gif", "webm"):
        fmt = "mp4"

    output_path = (args.output or input_path.with_suffix(f".{fmt}")).resolve()

    speed_val = 1.0
    if args.speed:
        clean_speed = args.speed.lower().rstrip("x")
        try:
            speed_val = float(clean_speed)
        except ValueError:
            speed_val = 1.0

    config = VideoConfig(
        diagram=mermaid_code,
        direction=args.direction,
        speed=speed_val,
        fps=args.fps,
        quality=args.quality,
        aspect=args.aspect,
        format=fmt,
        theme=args.theme,
        duration=args.duration,
        hold_seconds=args.hold,
        codec=args.codec,
    )

    w, h = config.resolution
    print("\n  +-- Inkpress Ultra-HD Video Generator ------------------+")
    print(f"  | Input     : {input_path.name}")
    print(f"  | Output    : {output_path.name}")
    print(f"  | Resolution: {w}x{h} ({config.aspect} {config.quality.upper()}) @ {config.target_fps} FPS")
    print(f"  | Direction : {config.direction} | Speed: {config.speed}x | Theme: {config.theme}")
    print("  +-------------------------------------------------------+\n")

    renderer = MermaidVideoRenderer(config)

    def print_progress(p: float):
        percent = int(p * 100)
        bar_len = 30
        filled = int(bar_len * p)
        bar = "=" * filled + "-" * (bar_len - filled)
        sys.stdout.write(f"\r  Rendering: [{bar}] {percent}%")
        sys.stdout.flush()

    try:
        asyncio.run(renderer.render_to_file(output_path, progress_callback=print_progress))
        print(f"\n\n[+] Video generated successfully: {output_path}")
        size_mb = output_path.stat().st_size / (1024 * 1024)
        print(f"[+] Output size: {size_mb:.2f} MB\n")
    except Exception as err:
        print(f"\n[!] Error during video generation: {err}", file=sys.stderr)
        sys.exit(1)


def main() -> None:
    if len(sys.argv) == 1:
        run_server()
        return

    first_arg = sys.argv[1].lower()

    if first_arg in ("init", "setup", "--init", "--setup"):
        setup_environment()
        return

    if first_arg in ("serve", "server", "start"):
        run_server()
        return

    if first_arg in ("mermaid", "mmd"):
        handle_mermaid_command(sys.argv[2:])
        return

    if first_arg in ("extract-diagrams", "extract", "extract-mermaid"):
        handle_extract_diagrams_command(sys.argv[2:])
        return

    if first_arg in ("video", "animate", "mermaid2video"):
        handle_video_command(sys.argv[2:])
        return

    if first_arg in ("img2pdf", "images-to-pdf", "imgpdf"):
        from inkpress.images_to_pdf import main as img_main
        sys.argv.pop(1)
        sys.exit(img_main())

    if first_arg in ("pdf2img", "pdf-to-images"):
        if len(sys.argv) < 3:
            print("Usage: inkpress pdf2img <input.pdf> [-o output.zip] [--dpi 300]")
            sys.exit(1)
        pdf_path = Path(sys.argv[2]).resolve()
        if not pdf_path.exists():
            print(f"Error: file not found: {pdf_path}", file=sys.stderr)
            sys.exit(1)
        out_zip = pdf_path.with_suffix(".zip")
        zip_bytes = extract_pdf_to_images(pdf_path.read_bytes(), fmt="png", dpi=300)
        out_zip.write_bytes(zip_bytes)
        print(f"[+] Extracted pages saved to: {out_zip}")
        return

    # Standard Markdown to PDF conversion
    parser = argparse.ArgumentParser(
        prog="inkpress",
        description="Convert Markdown to a styled Dark/Light PDF, or run 'inkpress' with no args to launch server.",
    )
    parser.add_argument(
        "input",
        type=Path,
        nargs="?",
        default=None,
        help="Path to the input Markdown (.md) file",
    )
    parser.add_argument(
        "-o", "--output",
        type=Path,
        default=None,
        help="Path for the output PDF",
    )
    parser.add_argument(
        "-s", "--style",
        type=Path,
        default=None,
        help="Path to a custom CSS stylesheet",
    )
    parser.add_argument(
        "-w", "--white",
        action="store_true",
        help="Use built-in white theme stylesheet",
    )
    parser.add_argument(
        "--renderer",
        choices=("chromium", "pandoc"),
        default="chromium",
        help="PDF renderer backend: Chromium (default) or Pandoc + LaTeX",
    )
    parser.add_argument(
        "--pdf-engine",
        choices=("xelatex", "lualatex"),
        default="xelatex",
        help="LaTeX engine for Pandoc renderer",
    )
    parser.add_argument(
        "--mainfont",
        type=str,
        default=None,
        help="Font override",
    )
    parser.add_argument(
        "--lang",
        type=str,
        default="hi",
        help="Language code. Default: hi",
    )
    args = parser.parse_args()

    if not args.input:
        run_server()
        return

    input_path: Path = args.input.resolve()
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    output_path: Path = (args.output or input_path.with_suffix(".pdf")).resolve()
    theme = "white" if args.white else "black"

    print("Inkpress")
    print(f"  Input : {input_path.name}")
    print(f"  Output: {output_path.name}")
    print(f"  Theme : {theme}")
    print(f"  Render: {args.renderer}")

    try:
        file_size = convert_markdown_to_pdf(
            input_path=input_path,
            output_path=output_path,
            theme=theme,
            custom_css_path=args.style,
            renderer=args.renderer,
            pdf_engine=args.pdf_engine,
            mainfont=args.mainfont,
            language=args.lang,
        )
    except Exception as err:
        print(f"Error: {err}", file=sys.stderr)
        sys.exit(1)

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
