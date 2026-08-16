# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Integration tests for CLI entrypoints and argument parsing.
"""
from __future__ import annotations

import sys
from pathlib import Path
import pytest
from unittest.mock import patch

from inkpress.cli import main as inkpress_main
from inkpress.images_to_pdf import main as images_to_pdf_main


@pytest.mark.integration
class TestCLI:
    def test_inkpress_cli_missing_input_file(self, capsys: pytest.CaptureFixture):
        test_args = ["inkpress", "non_existent_file.md"]
        with patch.object(sys, "argv", test_args):
            with pytest.raises(SystemExit) as exc:
                inkpress_main()
            assert exc.value.code == 1
        captured = capsys.readouterr()
        assert "Error: input file not found" in captured.err

    def test_images_to_pdf_cli_non_existent_folder(self, capsys: pytest.CaptureFixture):
        test_args = ["images_to_pdf", "non_existent_folder_path"]
        with patch.object(sys, "argv", test_args):
            code = images_to_pdf_main()
            assert code == 1
        captured = capsys.readouterr()
        assert "input folder not found" in captured.err

    def test_images_to_pdf_cli_success(self, sample_image_folder: Path, tmp_path: Path, capsys: pytest.CaptureFixture):
        out_pdf = tmp_path / "output_cli.pdf"
        test_args = ["images_to_pdf", str(sample_image_folder), "-o", str(out_pdf)]
        with patch.object(sys, "argv", test_args):
            code = images_to_pdf_main()
            assert code == 0
        captured = capsys.readouterr()
        assert str(out_pdf) in captured.out
        assert out_pdf.exists()
