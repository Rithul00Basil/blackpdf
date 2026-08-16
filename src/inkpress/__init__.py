# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Inkpress — Aesthetic Dark-Mode Markdown to PDF Converter, Mermaid 8K Studio & Document Workstation.
"""

__version__ = "2.0.0"
__author__ = "Rithul Basil and Inkpress Contributors"
__license__ = "Apache-2.0"

from inkpress.converter import convert_markdown_to_pdf
from inkpress.images import convert_folder_to_pdf, extract_pdf_to_images
from inkpress.parsers import MarkdownPipeline
from inkpress.mermaid import (
    render_mermaid,
    render_mermaid_async,
    extract_mermaid_blocks,
    extract_and_render_markdown_zip,
)
from inkpress.mermaid_preprocessor import MermaidTextPreprocessor
from inkpress.mermaid_fault_tolerance import MermaidFaultToleranceEngine
from inkpress.svg_sanitizer import SvgSanitizer
from inkpress.video import VideoConfig, MermaidVideoRenderer

__all__ = [
    "__version__",
    "convert_markdown_to_pdf",
    "convert_folder_to_pdf",
    "extract_pdf_to_images",
    "MarkdownPipeline",
    "render_mermaid",
    "render_mermaid_async",
    "extract_mermaid_blocks",
    "extract_and_render_markdown_zip",
    "MermaidTextPreprocessor",
    "MermaidFaultToleranceEngine",
    "SvgSanitizer",
    "VideoConfig",
    "MermaidVideoRenderer",
]
