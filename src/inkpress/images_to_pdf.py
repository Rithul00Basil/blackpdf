# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
CLI wrapper for image folder to PDF conversion.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from inkpress.images import convert_folder_to_pdf


def main() -> int:
    parser = argparse.ArgumentParser(description="Combine all images in a folder into a single PDF.")
    parser.add_argument("input_folder", help="Folder containing images to combine")
    parser.add_argument("-o", "--output", help="Output PDF path")
    parser.add_argument("-q", "--quality", type=int, default=80, help="JPEG quality (1-100). Default: 80")
    parser.add_argument("-m", "--max-dim", type=int, default=2500, help="Maximum dimension. Default: 2500")
    args = parser.parse_args()

    input_folder = Path(args.input_folder).expanduser().resolve()
    if not input_folder.exists() or not input_folder.is_dir():
        print(f"Error: input folder not found: {input_folder}", file=sys.stderr)
        return 1

    out_path = Path(args.output).expanduser().resolve() if args.output else input_folder.parent / f"{input_folder.name}.pdf"

    try:
        final_output = convert_folder_to_pdf(
            input_folder=input_folder,
            output_path=out_path,
            quality=args.quality,
            max_dim=args.max_dim,
        )
    except Exception as exc:
        print(f"Failed to create PDF: {exc}", file=sys.stderr)
        return 1

    print(final_output.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
