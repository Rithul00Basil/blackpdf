# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Unit tests for Inkpress markdown parser, Pygments styling, admonitions, and placeholders.
"""
from __future__ import annotations

import pytest
from inkpress.parsers import MarkdownPipeline, ParseContext


@pytest.mark.unit
class TestMarkdownParser:
    def test_basic_markdown_conversion(self):
        md = "# Heading 1\n\nParagraph with **bold** and *italic*."
        html = MarkdownPipeline.convert(md, theme="black")
        assert "<h1" in html
        assert "Heading 1</h1>" in html
        assert "<strong>bold</strong>" in html
        assert "<em>italic</em>" in html

    def test_pygments_syntax_highlighting_black_theme(self):
        md = "```python\nx = 42\n```"
        html_black = MarkdownPipeline.convert(md, theme="black")
        assert 'class="codehilite"' in html_black
        assert "style=" in html_black

    def test_pygments_syntax_highlighting_white_theme(self):
        md = "```python\nx = 42\n```"
        html_white = MarkdownPipeline.convert(md, theme="white")
        assert 'class="codehilite"' in html_white
        assert "style=" in html_white

    @pytest.mark.parametrize("admonition_type,expected_title", [
        ("NOTE", "Note"),
        ("WARNING", "Warning"),
        ("IMPORTANT", "Important"),
        ("TIP", "Tip"),
        ("CAUTION", "Caution"),
    ])
    def test_admonitions_transformation(self, admonition_type: str, expected_title: str):
        md = f"> [!{admonition_type}]\n> This is test content for {admonition_type}."
        html = MarkdownPipeline.convert(md)
        assert f'class="admonition admonition-{admonition_type.lower()}"' in html
        assert f'<p class="admonition-title">{expected_title}</p>' in html
        assert f"This is test content for {admonition_type}." in html

    def test_mermaid_protection_and_restoration(self):
        raw_md = "```mermaid\ngraph LR\n  A --> B\n```"
        ctx = ParseContext()
        protected = MarkdownPipeline.protect_mermaid(raw_md, ctx)
        assert "data-mermaid-placeholder=" in protected
        assert "graph LR" not in protected

        restored = MarkdownPipeline.restore_mermaid(protected, ctx)
        assert 'class="mermaid-source"' in restored
        assert '<code class="language-mermaid">graph LR' in restored

    def test_latex_math_protection_and_restoration(self):
        raw_md = "Energy: $E = mc^2$ and block $$\\int x dx$$"
        ctx = ParseContext()
        protected = MarkdownPipeline.protect_math(raw_md, ctx)
        assert 'data-math="MATH_PH_' in protected

        restored = MarkdownPipeline.restore_math(protected, ctx)
        assert "$E = mc^2$" in restored
        assert "$$\\int x dx$$" in restored

    def test_tables_and_smart_quotes(self):
        md = """| Col A | Col B |
|---|---|
| "Val 1" | Val 2 |"""
        html = MarkdownPipeline.convert(md)
        assert "<table>" in html
        assert "<th>Col A</th>" in html
        assert "<td>" in html
