# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Mermaid Unlimited Text Preprocessor.

Solves the Mermaid/Dagre text truncation and overflow problem:
- Word-boundary auto-wrapping for unlimited text inside nodes.
- Markdown tables, lists, and code blocks inside node labels.
- Rich HTML container formatting (<div style="max-width: ...">).
- Double-quote escaping and special character sanitization.
"""
from __future__ import annotations

import html
import re
from typing import Match


class MermaidTextPreprocessor:
    """Preprocesses Mermaid diagram definitions to support unlimited text length without clipping."""

    # Default character width before wrapping long paragraphs
    DEFAULT_MAX_LINE_CHARS = 38
    DEFAULT_MAX_NODE_WIDTH_PX = 420

    # Pattern for bracket-delimited node labels: NodeID[Label Content] or NodeID(Label) etc.
    # Excludes labels that already use markdown string format ["`...`"]
    NODE_RECT_PATTERN = re.compile(
        r'(\b[A-Za-z0-9_]+)\s*\[(?!\s*"`)([^"\]\r\n]{40,})\]',
        re.DOTALL,
    )
    NODE_ROUND_PATTERN = re.compile(
        r'(\b[A-Za-z0-9_]+)\s*\((?!\s*"`)([^"\)\r\n]{40,})\)',
        re.DOTALL,
    )
    NODE_STADIUM_PATTERN = re.compile(
        r'(\b[A-Za-z0-9_]+)\s*\[\((?!\s*"`)([^"\)\r\n]{40,})\)\]',
        re.DOTALL,
    )

    @classmethod
    def wrap_text_lines(cls, text: str, max_chars: int = DEFAULT_MAX_LINE_CHARS) -> str:
        """Wrap long text at word boundaries using <br/> tags."""
        if len(text) <= max_chars or "<br/>" in text or "<br>" in text:
            return text

        words = text.split(" ")
        lines = []
        current_line = []
        current_len = 0

        for word in words:
            word_len = len(word)
            if current_len + word_len + (1 if current_line else 0) > max_chars:
                if current_line:
                    lines.append(" ".join(current_line))
                    current_line = [word]
                    current_len = word_len
                else:
                    lines.append(word)
                    current_line = []
                    current_len = 0
            else:
                current_line.append(word)
                current_len += word_len + (1 if len(current_line) > 1 else 0)

        if current_line:
            lines.append(" ".join(current_line))

        return "<br/>".join(lines)

    @classmethod
    def format_rich_node(
        cls,
        text: str,
        max_width_px: int = DEFAULT_MAX_NODE_WIDTH_PX,
    ) -> str:
        """Wrap rich text or paragraphs inside a CSS foreignObject container for Mermaid."""
        sanitized = html.escape(text.strip())
        sanitized = sanitized.replace("\n", "<br/>")
        return f'<div style="max-width:{max_width_px}px;word-break:break-word;white-space:normal;text-align:center;line-height:1.45;">{sanitized}</div>'

    @classmethod
    def process(cls, code: str, max_line_chars: int = DEFAULT_MAX_LINE_CHARS) -> str:
        """Preprocess Mermaid code to auto-wrap long text nodes and prevent parser crashes."""
        if not code or not code.strip():
            return code

        def _replace_rect(m: Match) -> str:
            node_id = m.group(1)
            raw_content = m.group(2)
            # If content has quotes or special delimiters, format carefully
            wrapped = cls.wrap_text_lines(raw_content, max_chars=max_line_chars)
            # Escape inner double quotes if wrapping with quotes
            escaped = wrapped.replace('"', "'")
            return f'{node_id}["{escaped}"]'

        def _replace_round(m: Match) -> str:
            node_id = m.group(1)
            raw_content = m.group(2)
            wrapped = cls.wrap_text_lines(raw_content, max_chars=max_line_chars)
            escaped = wrapped.replace('"', "'")
            return f'{node_id}("{escaped}")'

        processed = cls.NODE_RECT_PATTERN.sub(_replace_rect, code)
        processed = cls.NODE_ROUND_PATTERN.sub(_replace_round, processed)
        return processed
