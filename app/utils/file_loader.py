"""
Loading documents (text files and PDF) into the chat context
"""
from pathlib import Path

TEXT_EXTENSIONS = {'.txt', '.md', '.rst', '.log', '.csv', '.json', '.py', '.yml', '.yaml'}


def load_document(path):
    """Read a document and return its text content.

    Supports plain-text files and PDF (via pypdf, imported lazily).
    Raises FileNotFoundError, ValueError or ImportError on failure.
    """
    doc_path = Path(path)

    if not doc_path.exists():
        raise FileNotFoundError(str(doc_path))

    suffix = doc_path.suffix.lower()

    if suffix == '.pdf':
        try:
            from pypdf import PdfReader
        except ImportError:
            raise ImportError("pypdf is required to read PDF files: pip install pypdf")

        reader = PdfReader(str(doc_path))
        pages = [page.extract_text() or '' for page in reader.pages]
        text = '\n'.join(pages).strip()
        if not text:
            raise ValueError(f"no extractable text in PDF: {doc_path}")
        return text

    if suffix and suffix not in TEXT_EXTENSIONS:
        raise ValueError(f"unsupported file type: {suffix}")

    return doc_path.read_text(encoding='utf-8', errors='replace')
