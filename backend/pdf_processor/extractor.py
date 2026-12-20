import hashlib
import logging
from dataclasses import dataclass
from typing import Iterator, Optional

logger = logging.getLogger(__name__)


@dataclass
class ExtractedPage:
    page_number: int
    raw_text: str
    extraction_method: str  # "pymupdf", "pdfplumber", "ocr"
    char_count: int


class PDFExtractor:
    """Extracts text page-by-page from large PDFs with automatic OCR fallback."""

    MIN_TEXT_THRESHOLD = 40

    def __init__(self, ocr_enabled: bool = True) -> None:
        self.ocr_enabled = ocr_enabled

    @staticmethod
    def compute_sha256(file_path: str) -> str:
        digest = hashlib.sha256()
        with open(file_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def get_page_count(self, file_path: str) -> int:
        try:
            import fitz  # type: ignore

            with fitz.open(file_path) as doc:
                return len(doc)
        except ImportError:
            pass

        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            return len(pdf.pages)

    def iter_pages(self, file_path: str) -> Iterator[ExtractedPage]:
        """Yield extracted text for every page in the PDF without loading all into RAM."""
        fitz_mod = None
        try:
            import fitz  # type: ignore

            fitz_mod = fitz
        except ImportError:
            fitz_mod = None

        if fitz_mod is not None:
            with fitz_mod.open(file_path) as doc:
                for idx, page in enumerate(doc):
                    page_num = idx + 1
                    text = (page.get_text("text") or "").strip()
                    method = "pymupdf"
                    if len(text) < self.MIN_TEXT_THRESHOLD and self.ocr_enabled:
                        ocr_text = self._ocr_page_pypdfium(file_path, idx)
                        if len(ocr_text.strip()) > len(text):
                            text = ocr_text.strip()
                            method = "ocr"
                    yield ExtractedPage(
                        page_number=page_num,
                        raw_text=text,
                        extraction_method=method,
                        char_count=len(text),
                    )
            return

        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            for idx, page in enumerate(pdf.pages):
                page_num = idx + 1
                text = (page.extract_text(x_tolerance=2, y_tolerance=3) or "").strip()
                method = "pdfplumber"
                if len(text) < self.MIN_TEXT_THRESHOLD and self.ocr_enabled:
                    ocr_text = self._ocr_page_pypdfium(file_path, idx)
                    if len(ocr_text.strip()) > len(text):
                        text = ocr_text.strip()
                        method = "ocr"
                yield ExtractedPage(
                    page_number=page_num,
                    raw_text=text,
                    extraction_method=method,
                    char_count=len(text),
                )

    def _ocr_page_pypdfium(self, file_path: str, page_index: int) -> str:
        """Render a PDF page to a bitmap via pypdfium2 and run Tesseract OCR if installed."""
        try:
            import pypdfium2 as pdfium
            import pytesseract  # type: ignore
        except ImportError:
            return ""

        try:
            pdf = pdfium.PdfDocument(file_path)
            try:
                page = pdf[page_index]
                bitmap = page.render(scale=2.0)
                pil_image = bitmap.to_pil()
                text = pytesseract.image_to_string(pil_image) or ""
                return text
            finally:
                pdf.close()
        except Exception as exc:
            logger.debug("OCR failed on page %d: %s", page_index + 1, exc)
            return ""

