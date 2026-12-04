"""Tests for document loading (text files and PDF)"""
import pytest
from pathlib import Path
from tempfile import TemporaryDirectory

from utils.file_loader import load_document


class TestFileLoader:
    """Test suite for load_document"""

    def test_load_text_file(self):
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "notes.txt"
            path.write_text("Hello document", encoding='utf-8')

            assert load_document(str(path)) == "Hello document"

    def test_load_markdown_file(self):
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "readme.md"
            path.write_text("# Title\n\nBody", encoding='utf-8')

            assert "# Title" in load_document(str(path))

    def test_missing_file(self):
        with pytest.raises(FileNotFoundError):
            load_document("/nonexistent/file.txt")

    def test_unsupported_extension(self):
        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "binary.exe"
            path.write_bytes(b"\x00\x01\x02")

            with pytest.raises(ValueError):
                load_document(str(path))

    def test_load_pdf(self):
        pytest.importorskip("pypdf")
        from pypdf import PdfWriter

        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "doc.pdf"
            writer = PdfWriter()
            writer.add_blank_page(width=72, height=72)
            with open(path, "wb") as f:
                writer.write(f)

            # A blank page has no text -> ValueError
            with pytest.raises(ValueError):
                load_document(str(path))

    def test_load_invalid_pdf(self):
        pytest.importorskip("pypdf")

        with TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "broken.pdf"
            path.write_bytes(b"not a real pdf")

            with pytest.raises(Exception):
                load_document(str(path))
