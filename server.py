#!/usr/bin/env python3
# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Inkpress Web Server.
Legacy compatibility wrapper importing from the modular inkpress package.
"""
from __future__ import annotations

import sys
from pathlib import Path

src_path = str((Path(__file__).resolve().parent / "src").resolve())
if sys.path[0] != src_path:
    sys.path.insert(0, src_path)

import inkpress.server
import inkpress.parsers

app = inkpress.server.app
main = inkpress.server.main
downloads_store = inkpress.server.downloads_store
sanitize_filename = inkpress.server.sanitize_filename
MarkdownPipeline = inkpress.parsers.MarkdownPipeline

def md_to_html(text: str, theme: str = "black") -> str:
    return MarkdownPipeline.convert(text, theme=theme)

def _protect_math(text: str) -> str:
    from inkpress.parsers import ParseContext
    return MarkdownPipeline.protect_math(text, ParseContext())

def _restore_math(html: str) -> str:
    return html

def _protect_mermaid(text: str) -> str:
    from inkpress.parsers import ParseContext
    return MarkdownPipeline.protect_mermaid(text, ParseContext())

def _restore_mermaid(html: str) -> str:
    return html

def _transform_admonitions(html: str) -> str:
    return MarkdownPipeline.transform_admonitions(html)

_downloads = downloads_store._store


if __name__ == "__main__":
    main()
