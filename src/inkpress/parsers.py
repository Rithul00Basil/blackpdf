# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Stateless, thread-safe Markdown, Mermaid, LaTeX Math, and Admonition parsers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from html import escape
import markdown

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

_MERMAID_FENCE_PATTERN = re.compile(
    r"^[ \t]*((?:`{3,}|~{3,}))[ \t]*mermaid(?:[ \t]+[^\r\n]*)?[ \t]*\r?\n(.*?)\r?\n[ \t]*\1[ \t]*$",
    re.IGNORECASE | re.MULTILINE | re.DOTALL,
)
_MERMAID_FENCE_HEADER_PATTERN = re.compile(
    r"^[ \t]*((?:`{3,}|~{3,}))[ \t]*\r?\n[ \t]*mermaid(?:[ \t]+[^\r\n]*)?[ \t]*\r?\n(.*?)\r?\n[ \t]*\1[ \t]*$",
    re.IGNORECASE | re.MULTILINE | re.DOTALL,
)

MD_EXTENSIONS = [
    "extra",
    "codehilite",
    "toc",
    "smarty",
    "sane_lists",
]

MD_EXTENSION_CONFIGS_BLACK = {
    "codehilite": {
        "noclasses": True,
        "pygments_style": "monokai",
        "linenums": False,
        "guess_lang": True,
    },
    "toc": {"permalink": False},
}

MD_EXTENSION_CONFIGS_WHITE = {
    "codehilite": {
        "noclasses": True,
        "pygments_style": "friendly",
        "linenums": False,
        "guess_lang": True,
    },
    "toc": {"permalink": False},
}


@dataclass
class ParseContext:
    mermaid_placeholders: dict[str, str] = field(default_factory=dict)
    mermaid_counter: int = 0
    math_placeholders: dict[str, str] = field(default_factory=dict)
    math_counter: int = 0


class MarkdownPipeline:
    """Thread-safe, re-entrant Markdown processing pipeline."""

    @classmethod
    def protect_mermaid(cls, text: str, ctx: ParseContext) -> str:
        def _replace(m: re.Match[str]) -> str:
            ctx.mermaid_counter += 1
            key = f"MERMAID_PH_{ctx.mermaid_counter}"
            ctx.mermaid_placeholders[key] = m.group(2).strip("\r\n")
            return f'\n<div data-mermaid-placeholder="{key}"></div>\n'

        text = _MERMAID_FENCE_PATTERN.sub(_replace, text)
        return _MERMAID_FENCE_HEADER_PATTERN.sub(_replace, text)

    @classmethod
    def restore_mermaid(cls, html: str, ctx: ParseContext) -> str:
        for key, source in ctx.mermaid_placeholders.items():
            safe_source = escape(source)
            rendered_block = (
                '<pre class="mermaid-source"><code class="language-mermaid">'
                f"{safe_source}"
                "</code></pre>"
            )
            html = html.replace(f'<div data-mermaid-placeholder="{key}"></div>', rendered_block)
        return html

    @classmethod
    def protect_math(cls, text: str, ctx: ParseContext) -> str:
        def _replace(m: re.Match[str]) -> str:
            ctx.math_counter += 1
            key = f"MATH_PH_{ctx.math_counter}"
            ctx.math_placeholders[key] = m.group(0)
            return f'<span data-math="{key}"></span>'

        text = re.sub(r'\$\$(.+?)\$\$', _replace, text, flags=re.DOTALL)
        text = re.sub(r'(?<!\\)\$([^\$\n]+?)(?<!\\)\$', _replace, text)
        return text

    @classmethod
    def restore_math(cls, html: str, ctx: ParseContext) -> str:
        for key, original in ctx.math_placeholders.items():
            html = html.replace(f'<span data-math="{key}"></span>', original)
        return html

    @classmethod
    def transform_admonitions(cls, html: str) -> str:
        def _replace_blockquote(m: re.Match[str]) -> str:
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
            title = _ADMONITION_TYPES.get(level, level.title())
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

    @classmethod
    def convert(cls, text: str, theme: str = "black") -> str:
        ctx = ParseContext()
        text = cls.protect_mermaid(text, ctx)
        text = cls.protect_math(text, ctx)

        ext_configs = MD_EXTENSION_CONFIGS_WHITE if theme.lower() == "white" else MD_EXTENSION_CONFIGS_BLACK
        md = markdown.Markdown(
            extensions=MD_EXTENSIONS,
            extension_configs=ext_configs,
            output_format="html5",
        )
        html = md.convert(text)
        html = cls.restore_mermaid(html, ctx)
        html = cls.restore_math(html, ctx)
        return cls.transform_admonitions(html)
