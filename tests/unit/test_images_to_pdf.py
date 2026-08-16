# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Unit tests for images.py (natural sorting, alpha compositing, dimension downscaling, PDF generation).
"""
from __future__ import annotations

from pathlib import Path
import pytest
from PIL import Image
import fitz

from inkpress.images import (
    natural_sort_key,
    discover_images,
    prepare_image,
    convert_folder_to_pdf,
)


@pytest.mark.unit
class TestImagesToPdf:
    def test_natural_sort_key(self):
        files = [Path("page_10.png"), Path("page_2.png"), Path("page_1.png"), Path("page_20.png")]
        sorted_files = sorted(files, key=natural_sort_key)
        expected = [Path("page_1.png"), Path("page_2.png"), Path("page_10.png"), Path("page_20.png")]
        assert sorted_files == expected

    def test_discover_images_filters_and_sorts(self, sample_image_folder: Path):
        discovered = discover_images(sample_image_folder)
        names = [p.name for p in discovered]
        assert "ignore_me.txt" not in names
        assert names == ["page_1.png", "page_2.png", "page_3.jpg", "page_10.png"]

    def test_prepare_image_rgba_to_rgb_compositing(self, tmp_path: Path):
        rgba_path = tmp_path / "alpha.png"
        img = Image.new("RGBA", (200, 200), (255, 0, 0, 128))
        img.save(rgba_path)

        prepared = prepare_image(rgba_path)
        assert prepared.mode == "RGB"
        assert prepared.size == (200, 200)

    def test_prepare_image_max_dim_resizing(self, tmp_path: Path):
        large_path = tmp_path / "large.jpg"
        img = Image.new("RGB", (4000, 2000), (0, 255, 0))
        img.save(large_path)

        prepared = prepare_image(large_path, max_dim=2000)
        assert prepared.size == (2000, 1000)

    def test_convert_folder_to_pdf_success(self, sample_image_folder: Path, tmp_path: Path):
        out_pdf = tmp_path / "combined.pdf"
        result = convert_folder_to_pdf(sample_image_folder, out_pdf, quality=85, max_dim=2000)

        assert result.exists()
        doc = fitz.open(result)
        assert len(doc) == 4
        doc.close()

    def test_convert_empty_folder_raises_value_error(self, tmp_path: Path):
        empty_dir = tmp_path / "empty_dir"
        empty_dir.mkdir()

        with pytest.raises(ValueError, match="No supported images found"):
            convert_folder_to_pdf(empty_dir, tmp_path / "out.pdf")
