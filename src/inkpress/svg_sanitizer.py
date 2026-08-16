# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Server-Side SVG Sanitizer to neutralize SVG XSS, dangerous XML entities,
embedded scripts, and SSRF payloads in standalone SVG diagram exports.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Set

FORBIDDEN_SVG_TAGS: Set[str] = {
    "script",
    "iframe",
    "object",
    "embed",
    "meta",
    "link",
    "base",
    "form",
    "input",
    "button",
    "select",
    "textarea",
    "feimage",
    "use",
    "applet",
    "audio",
    "video",
}

EVENT_ATTR_PATTERN = re.compile(r"^on[a-z0-9_-]+", re.IGNORECASE)
DANGEROUS_PROTOCOLS = re.compile(r"^\s*(javascript:|vbscript:|data:text/html|file:)", re.IGNORECASE)
XML_NAMESPACE_PATTERN = re.compile(r"\{.*\}")


class SvgSanitizationError(Exception):
    """Raised when an SVG contains invalid or malicious structure."""
    pass


class SvgSanitizer:
    """Robust standalone XML sanitizer for Mermaid-generated vector graphics."""

    @classmethod
    def sanitize(cls, svg_text: str) -> str:
        """Parse and sanitize an SVG string, stripping scripts, event handlers, and unsafe URLs."""
        if not svg_text or not svg_text.strip():
            return ""

        cleaned_source = svg_text.strip()

        ET.register_namespace("", "http://www.w3.org/2000/svg")
        ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

        try:
            root = ET.fromstring(cleaned_source)
        except ET.ParseError as e:
            raise SvgSanitizationError(f"Malformed SVG XML: {e}") from e

        cls._clean_element(root)

        return ET.tostring(root, encoding="utf-8", method="xml").decode("utf-8")

    @classmethod
    def _clean_element(cls, elem: ET.Element) -> None:
        """Recursively scrub an XML element and its children."""
        to_remove = []
        for child in list(elem):
            tag_name = XML_NAMESPACE_PATTERN.sub("", child.tag).lower()
            if tag_name in FORBIDDEN_SVG_TAGS:
                to_remove.append(child)
            else:
                cls._clean_element(child)

        for child in to_remove:
            elem.remove(child)

        attrs_to_delete = []
        for attr, val in elem.attrib.items():
            attr_name = XML_NAMESPACE_PATTERN.sub("", attr).lower()

            if EVENT_ATTR_PATTERN.match(attr_name):
                attrs_to_delete.append(attr)
                continue

            if attr_name in ("href", "xlink:href", "src"):
                if DANGEROUS_PROTOCOLS.search(str(val)):
                    attrs_to_delete.append(attr)

        for attr in attrs_to_delete:
            del elem.attrib[attr]
