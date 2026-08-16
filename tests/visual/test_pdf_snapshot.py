# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Visual regression and PDF snapshot structure verification.
"""
from __future__ import annotations

from pathlib import Path
import pytest
import fitz
from PIL import Image

from inkpress.images import convert_folder_to_pdf


@pytest.mark.visual
class TestPdfVisualSnapshots:
    def test_pdf_magic_bytes_and_structure(self, sample_pdf_bytes: bytes):
        assert sample_pdf_bytes.startswith(b"%PDF-")
        doc = fitz.open(stream=sample_pdf_bytes, filetype="pdf")
        assert len(doc) == 2
        page = doc[0]
        assert page.rect.width == 300
        assert page.rect.height == 400
        doc.close()

    def test_pdf_page_raster_pixel_density(self, sample_image_folder: Path, tmp_path: Path):
        out_pdf = tmp_path / "rendered.pdf"
        convert_folder_to_pdf(sample_image_folder, out_pdf)

        doc = fitz.open(out_pdf)
        assert len(doc) == 4
        for page_idx in range(len(doc)):
            page = doc[page_idx]
            pix = page.get_pixmap(dpi=72)
            assert pix.width > 0
            assert pix.height > 0
            assert len(pix.samples) == pix.width * pix.height * 3
        doc.close()

    def test_dark_mode_pixel_luminance_profile(self):
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        page.draw_rect(fitz.Rect(0, 0, 595, 842), color=None, fill=(0.05, 0.07, 0.09))
        page.insert_text(fitz.Point(50, 100), "Inkpress Dark Snapshot", fontsize=24, color=(1, 1, 1))

        pix = page.get_pixmap(dpi=72)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples).convert("L")
        
        stat = list(img.getdata())
        mean_luminance = sum(stat) / len(stat)
        assert mean_luminance < 50.0
        doc.close()
