#!/usr/bin/env python3
# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Inkpress - Aesthetic Dark-Mode Markdown to PDF Converter.

Compatibility CLI launcher delegating to src/inkpress/cli.py.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

# Ensure src/ is at the head of sys.path
_src_dir = Path(__file__).resolve().parent / "src"
if str(_src_dir) not in sys.path:
    sys.path.insert(0, str(_src_dir))

# Ensure 'inkpress' package can always be imported safely
_pkg_init = _src_dir / "inkpress" / "__init__.py"
if _pkg_init.exists():
    _spec = importlib.util.spec_from_file_location("inkpress", str(_pkg_init), submodule_search_locations=[str(_pkg_init.parent)])
    if _spec and _spec.loader:
        _pkg_mod = importlib.util.module_from_spec(_spec)
        sys.modules["inkpress"] = _pkg_mod
        _spec.loader.exec_module(_pkg_mod)

from inkpress.cli import main
from inkpress.parsers import MarkdownPipeline, ParseContext
from inkpress.converter import (
    convert_markdown_to_pdf,
    find_binary,
    resolve_hindi_font,
    detect_hindi_font,
)

def convert_md_to_html(md_text: str) -> str:
    return MarkdownPipeline.convert(md_text, theme="black")

def _protect_mermaid(text: str) -> str:
    ctx = ParseContext()
    return MarkdownPipeline.protect_mermaid(text, ctx)

def _restore_mermaid(html: str) -> str:
    return html

def _transform_admonitions(html: str) -> str:
    return MarkdownPipeline.transform_admonitions(html)

def build_hindi_latex_header(script_dir: Path, font_name: str) -> str:
    template_path = (script_dir / "templates" / "pandoc-hindi-header.tex").resolve()
    if not template_path.exists():
        raise RuntimeError(f"Hindi LaTeX header template not found: {template_path}")
    return template_path.read_text(encoding="utf-8").replace("__INKPRESS_HINDI_FONT__", font_name)


if __name__ == "__main__":
    main()
