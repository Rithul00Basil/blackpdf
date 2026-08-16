# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Pytest global fixtures, synthetic asset generators, and mock environments.
"""
from __future__ import annotations

import io
import sys
from pathlib import Path
from typing import Generator
import pytest
from PIL import Image
from flask.testing import FlaskClient

src_dir = Path(__file__).resolve().parent.parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

# Evict shadowed root inkpress.py from sys.modules if not a package
if "inkpress" in sys.modules and not hasattr(sys.modules["inkpress"], "__path__"):
    del sys.modules["inkpress"]

from inkpress.server import app


@pytest.fixture
def client() -> Generator[FlaskClient, None, None]:
    """Provide a configured Flask test client."""
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture
def sample_markdown_text() -> str:
    """Return standard markdown featuring code blocks, math, mermaid, and admonitions."""
    return """# Title of Document

This is an introductory paragraph with **bold text** and `inline_code()`.

```python
def calculate_area(radius: float) -> float:
    import math
    return math.pi * (radius ** 2)
```

> [!NOTE]
> This is a note admonition box.

> [!WARNING]
> This is a warning admonition box.

```mermaid
flowchart TD
    A[Start] --> B{Decision}
    B -- Yes --> C[Result 1]
    B -- No --> D[Result 2]
```

$$\\int_{0}^{\\infty} e^{-x^2} dx = \\frac{\\sqrt{\\pi}}{2}$$

Inline math: $E = mc^2$.
"""


@pytest.fixture
def temp_markdown_file(tmp_path: Path, sample_markdown_text: str) -> Path:
    """Create a temporary markdown file."""
    md_file = tmp_path / "test_document.md"
    md_file.write_text(sample_markdown_text, encoding="utf-8")
    return md_file


@pytest.fixture
def sample_image_folder(tmp_path: Path) -> Path:
    """Generate a folder with numbered test images (natural sorting test)."""
    img_dir = tmp_path / "sample_images"
    img_dir.mkdir(parents=True, exist_ok=True)

    filenames = ["page_1.png", "page_2.png", "page_10.png", "page_3.jpg", "ignore_me.txt"]
    for name in filenames:
        target = img_dir / name
        if name.endswith(".txt"):
            target.write_text("not an image", encoding="utf-8")
        elif name.endswith(".jpg"):
            img = Image.new("RGB", (100, 150), color=(200, 50, 50))
            img.save(target, format="JPEG")
        else:
            img = Image.new("RGBA", (120, 180), color=(50, 100, 200, 180))
            img.save(target, format="PNG")

    return img_dir


@pytest.fixture
def sample_pdf_bytes() -> bytes:
    """Generate a minimal valid 2-page PDF in memory using PyMuPDF."""
    import fitz

    doc = fitz.open()
    page1 = doc.new_page(width=300, height=400)
    page1.draw_rect(fitz.Rect(10, 10, 290, 390), color=None, fill=(0.1, 0.1, 0.1))
    page1.insert_text(fitz.Point(30, 50), "Inkpress Page 1", fontsize=14, color=(1, 1, 1))

    page2 = doc.new_page(width=300, height=400)
    page2.draw_rect(fitz.Rect(10, 10, 290, 390), color=None, fill=(0.9, 0.9, 0.9))
    page2.insert_text(fitz.Point(30, 50), "Inkpress Page 2", fontsize=14, color=(0, 0, 0))

    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()
