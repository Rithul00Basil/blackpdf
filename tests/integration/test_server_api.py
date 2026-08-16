# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
"""
Integration tests for Flask Web Server routes and REST APIs.
"""
from __future__ import annotations

import io
import zipfile
import pytest
from flask.testing import FlaskClient
from inkpress.server import downloads_store, StoredDownload
import time


@pytest.mark.integration
class TestServerAPI:
    def test_landing_and_html_tools(self, client: FlaskClient):
        routes = ["/", "/md", "/mermaid2img", "/pdf2img", "/img2pdf"]
        for route in routes:
            response = client.get(route)
            assert response.status_code == 200

    def test_preview_endpoint(self, client: FlaskClient):
        payload = {
            "markdown": "# Header\n\nPreview body text.",
            "theme": "black",
        }
        res = client.post("/preview", json=payload)
        assert res.status_code == 200
        data = res.get_json()
        assert "html" in data
        assert "<h1" in data["html"]
        assert "Header</h1>" in data["html"]

    def test_mermaid2img_validation(self, client: FlaskClient):
        res = client.post("/api/mermaid2img", json={"diagram": ""})
        assert res.status_code == 400
        assert "error" in res.get_json()

    def test_mermaid_extract_validation(self, client: FlaskClient):
        res = client.post("/api/mermaid/extract", json={"markdown": "No mermaid blocks here."})
        assert res.status_code == 400
        assert "error" in res.get_json()

    def test_mermaid2video_validation(self, client: FlaskClient):
        res = client.post("/api/mermaid2video", json={"diagram": ""})
        assert res.status_code == 400
        assert "error" in res.get_json()

    def test_pdf2img_endpoint(self, client: FlaskClient, sample_pdf_bytes: bytes):
        data = {
            "file": (io.BytesIO(sample_pdf_bytes), "sample.pdf"),
            "format": "png",
            "dpi": "150",
            "filename": "extracted-pages",
        }
        res = client.post("/api/pdf2img", data=data, content_type="multipart/form-data")
        assert res.status_code == 200
        json_data = res.get_json()
        assert "token" in json_data

        token = json_data["token"]
        download_res = client.get(f"/api/download/{token}")
        assert download_res.status_code == 200
        assert download_res.mimetype == "application/zip"

        zip_buf = io.BytesIO(download_res.data)
        with zipfile.ZipFile(zip_buf, "r") as zf:
            namelist = zf.namelist()
            assert len(namelist) == 2
            assert "page_001.png" in namelist
            assert "page_002.png" in namelist

    def test_img2pdf_endpoint(self, client: FlaskClient):
        img1 = io.BytesIO()
        img2 = io.BytesIO()
        from PIL import Image
        Image.new("RGB", (200, 300), color=(255, 0, 0)).save(img1, "JPEG")
        Image.new("RGB", (300, 200), color=(0, 0, 255)).save(img2, "PNG")
        img1.seek(0)
        img2.seek(0)

        data = {
            "images": [
                (img1, "img1.jpg"),
                (img2, "img2.png"),
            ],
            "page_size": "A4",
            "orientation": "portrait",
            "order": "1,0",
            "filename": "combined-test",
        }
        res = client.post("/api/img2pdf", data=data, content_type="multipart/form-data")
        assert res.status_code == 200
        token = res.get_json()["token"]

        download_res = client.get(f"/api/download/{token}")
        assert download_res.status_code == 200
        assert download_res.mimetype == "application/pdf"
        assert "combined-test.pdf" in download_res.headers.get("Content-Disposition", "")

    def test_download_token_404_on_double_fetch(self, client: FlaskClient, sample_pdf_bytes: bytes):
        token = "test-token-12345"
        downloads_store.put(
            token,
            StoredDownload(
                data=sample_pdf_bytes,
                filename="test.pdf",
                mimetype="application/pdf",
                created_at=time.time(),
            )
        )

        res1 = client.get(f"/api/download/{token}")
        assert res1.status_code == 200

        res2 = client.get(f"/api/download/{token}")
        assert res2.status_code == 404
