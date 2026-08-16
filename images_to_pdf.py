#!/usr/bin/env python3
# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Combine all images in a folder into a single PDF.
Legacy compatibility wrapper importing from the modular inkpress package.
"""
from __future__ import annotations

import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent / "src"
if src_path.exists() and str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from inkpress.images_to_pdf import main
from inkpress.images import (
    natural_sort_key as _natural_sort_key,
    discover_images as _discover_images,
    prepare_image as _prepare_image,
    convert_folder_to_pdf,
)

def build_output_path(input_folder: Path, explicit_output: str | None) -> Path:
    if explicit_output:
        output_path = Path(explicit_output).expanduser()
        if output_path.suffix.lower() != ".pdf":
            output_path = output_path.with_suffix(".pdf")
        return output_path
    folder_name = input_folder.name or input_folder.resolve().name
    return input_folder.parent / f"{folder_name}.pdf"


if __name__ == "__main__":
    raise SystemExit(main())
