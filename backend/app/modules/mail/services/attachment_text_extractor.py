"""Turns attachment bytes into searchable text.

PDF (PyMuPDF), DOCX (python-docx) and plain-text files are supported; anything
else gives None. Never raises: a missing library or a corrupt file gives None
so syncing keeps going. Scanned PDFs without a text layer give little or
nothing (no OCR).
"""
import io
import logging
from pathlib import PurePath

logger = logging.getLogger(__name__)

MAX_EXTRACT_CHARS = 6000
PDF_EXTENSION = ".pdf"
DOCX_EXTENSION = ".docx"
LEGACY_DOC_EXTENSION = ".doc"
TEXT_EXTENSIONS = {".txt", ".csv", ".md", ".log", ".json"}


class AttachmentTextExtractor:
    def extract(self, filename: str | None, data: bytes) -> str | None:
        if not filename or not data:
            return None
        name = filename.lower()
        extension = PurePath(name).suffix
        try:
            if extension == PDF_EXTENSION:
                return self._extractPdf(data)
            if extension == DOCX_EXTENSION:
                return self._extractDocx(data)
            if extension == LEGACY_DOC_EXTENSION:
                logger.warning("Legacy .doc not supported: %s", name)
                return None
            if extension in TEXT_EXTENSIONS:
                return data.decode("utf-8", errors="replace")[:MAX_EXTRACT_CHARS]
        except Exception as exc:
            logger.warning("Text extraction failed for %s: %s", name, exc)
        return None

    def _extractPdf(self, data: bytes) -> str | None:
        try:
            import fitz
        except ImportError:
            logger.warning("pymupdf not installed; cannot extract PDF")
            return None
        document = fitz.open(stream=data, filetype="pdf")
        try:
            pages = [page.get_text() for page in document]
        finally:
            document.close()
        joined = "\n".join(text for text in pages if text.strip())
        return joined[:MAX_EXTRACT_CHARS] or None

    def _extractDocx(self, data: bytes) -> str | None:
        try:
            import docx
        except ImportError:
            logger.warning("python-docx not installed; cannot extract DOCX")
            return None
        document = docx.Document(io.BytesIO(data))
        paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)[:MAX_EXTRACT_CHARS] or None
