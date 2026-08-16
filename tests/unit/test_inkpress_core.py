# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Unit tests for converter.py & server.py helper functions.
"""
from __future__ import annotations

import pytest
from pathlib import Path
from inkpress.converter import find_binary, resolve_hindi_font
from inkpress.server import sanitize_filename


@pytest.mark.unit
class TestBlackpdfCore:
    def test_sanitize_filename(self):
        assert sanitize_filename("my report", "default.pdf", ".pdf") == "my report.pdf"
        assert sanitize_filename('bad:name/test?.pdf', "default.pdf", ".pdf") == "badnametest.pdf"
        assert sanitize_filename("", "fallback.pdf", ".pdf") == "fallback.pdf"
        assert sanitize_filename("already_correct.pdf", "fallback.pdf", ".pdf") == "already_correct.pdf"

    def test_resolve_hindi_font_explicit(self):
        font = resolve_hindi_font("Custom Devanagari")
        assert font == "Custom Devanagari"

    def test_find_binary_existing(self):
        import sys
        binary = find_binary("python") or find_binary(sys.executable)
        assert binary is not None
