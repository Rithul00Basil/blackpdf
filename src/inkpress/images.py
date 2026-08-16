# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
High-performance PyMuPDF and Pillow image conversion engine.
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path
from typing import Sequence

import fitz  # PyMuPDF
from PIL import Image as PILImage

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
NUMBER_PATTERN = re.compile(r"(\d+)")


def natural_sort_key(path: Path | str) -> list[object]:
    """Sort filenames with numbers naturally (e.g. page_2 before page_10)."""
    name = path.name if isinstance(path, Path) else path
    parts = NUMBER_PATTERN.split(name.lower())
    key: list[object] = []
    for part in parts:
        if part.isdigit():
            key.append(int(part))
        else:
            key.append(part)
    return key


def discover_images(input_folder: Path) -> list[Path]:
    """Find and naturally sort all valid image files in a folder."""
    return sorted(
        [
            item
            for item in input_folder.iterdir()
            if item.is_file() and item.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
        ],
        key=natural_sort_key,
    )


def prepare_image(
    image_input: Path | io.BytesIO | bytes,
    max_dim: int | None = 2500,
    background_color: tuple[int, int, int] = (0, 0, 0),
) -> PILImage.Image:
    """Load, flatten transparency, and downscale an image to max dimension."""
    if isinstance(image_input, bytes):
        fp = io.BytesIO(image_input)
    elif isinstance(image_input, io.BytesIO):
        fp = image_input
    else:
        fp = str(image_input)

    with PILImage.open(fp) as img:
        working = img
        if working.mode == "RGBA":
            bg = PILImage.new("RGB", working.size, background_color)
            bg.paste(working, mask=working.split()[3])
            working = bg
        elif working.mode != "RGB":
            working = working.convert("RGB")
        else:
            working = working.copy()

        if max_dim and max(working.size) > max_dim:
            scale = max_dim / max(working.size)
            new_size = (int(working.size[0] * scale), int(working.size[1] * scale))
            working = working.resize(new_size, PILImage.Resampling.LANCZOS)

        return working


def convert_images_to_pdf_bytes(
    images: Sequence[PILImage.Image],
    page_size: str = "A4",
    orientation: str = "portrait",
    margin_mm: int = 10,
    quality: int = 80,
    bg_color: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bytes:
    """Combine a sequence of PIL images into a styled PDF byte buffer."""
    SIZES = {
        "A4": (595, 842),
        "LETTER": (612, 792),
        "A3": (842, 1191),
    }
    pw, ph = SIZES.get(page_size.upper(), (595, 842))
    if orientation.lower() == "landscape":
        pw, ph = ph, pw

    margin_pt = margin_mm * 2.835
    usable_w = max(10.0, pw - 2 * margin_pt)
    usable_h = max(10.0, ph - 2 * margin_pt)

    pdf_doc = fitz.open()
    try:
        for img in images:
            page = pdf_doc.new_page(width=pw, height=ph)
            page.draw_rect(fitz.Rect(0, 0, pw, ph), color=None, fill=bg_color)

            img_buf = io.BytesIO()
            img.save(img_buf, "JPEG", quality=quality, optimize=True)
            img_buf.seek(0)

            iw, ih = img.size
            scale = min(usable_w / iw, usable_h / ih)
            nw, nh = iw * scale, ih * scale
            x = margin_pt + (usable_w - nw) / 2
            y = margin_pt + (usable_h - nh) / 2

            page.insert_image(fitz.Rect(x, y, x + nw, y + nh), stream=img_buf.read())

        buf = io.BytesIO()
        pdf_doc.save(buf, garbage=4, deflate=True)
        return buf.getvalue()
    finally:
        pdf_doc.close()


def convert_folder_to_pdf(
    input_folder: Path,
    output_path: Path,
    quality: int = 80,
    max_dim: int = 2500,
    page_size: str = "A4",
    margin_mm: int = 0,
) -> Path:
    """CLI image folder to PDF converter."""
    image_paths = discover_images(input_folder)
    if not image_paths:
        raise ValueError(f"No supported images found in: {input_folder}")

    pdf_doc = fitz.open()
    try:
        for path in image_paths:
            img = prepare_image(path, max_dim=max_dim, background_color=(0, 0, 0))
            iw, ih = img.size
            page = pdf_doc.new_page(width=iw, height=ih)

            img_buf = io.BytesIO()
            img.save(img_buf, "JPEG", quality=quality, optimize=True)
            img_buf.seek(0)

            page.insert_image(page.rect, stream=img_buf.read())
            img.close()

        output_path.parent.mkdir(parents=True, exist_ok=True)
        pdf_doc.save(str(output_path), garbage=4, deflate=True)
    finally:
        pdf_doc.close()

    return output_path


def extract_pdf_to_images(
    pdf_bytes: bytes,
    fmt: str = "png",
    dpi: int = 300,
    max_pages: int = 200,
) -> bytes:
    """Extract all pages from a PDF into a compressed ZIP file."""
    clamped_dpi = max(72, min(int(dpi), 600))
    fmt = fmt.lower()
    if fmt not in ("png", "jpg", "jpeg", "webp"):
        fmt = "png"

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        if len(doc) > max_pages:
            raise ValueError(f"PDF exceeds maximum {max_pages} pages limit.")

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for i, page in enumerate(doc):
                mat = fitz.Matrix(clamped_dpi / 72, clamped_dpi / 72)
                pix = page.get_pixmap(matrix=mat, alpha=False)

                img_buf = io.BytesIO()
                if fmt == "png":
                    img_buf.write(pix.tobytes("png"))
                    ext = "png"
                elif fmt in ("jpg", "jpeg"):
                    img_buf.write(pix.tobytes("jpeg"))
                    ext = "jpg"
                else:
                    pil_img = PILImage.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    pil_img.save(img_buf, "WEBP", quality=95, method=6)
                    ext = "webp"

                zf.writestr(f"page_{i + 1:03d}.{ext}", img_buf.getvalue())

        return buf.getvalue()
    finally:
        doc.close()
