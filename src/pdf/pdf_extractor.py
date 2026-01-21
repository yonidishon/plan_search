from pathlib import Path
import logging
import pdfplumber
from .ocr_handler import OCRHandler

logger = logging.getLogger('council_search.pdf.extractor')


class PDFTextExtractor:
    """Extracts text from PDFs with OCR fallback"""

    def __init__(self, use_ocr: bool = True, ocr_language: str = 'heb',
                 min_text_length: int = 100):
        self.use_ocr = use_ocr
        self.ocr_language = ocr_language
        self.min_text_length = min_text_length
        self.ocr_handler = OCRHandler(language=ocr_language) if use_ocr else None

    def extract_text(self, pdf_path: Path) -> tuple[str, str]:
        """
        Extract text from PDF

        Returns:
            (text, status) where status is 'success', 'ocr_used', 'failed', or 'blank'
        """
        logger.debug(f"Extracting text from: {pdf_path.name}")

        # Try pdfplumber first
        text = self._extract_with_pdfplumber(pdf_path)

        if len(text.strip()) >= self.min_text_length:
            logger.debug(f"Successfully extracted {len(text)} characters with pdfplumber")
            return text, 'success'

        # If text too short and OCR enabled, try OCR
        if self.use_ocr and self.ocr_handler:
            logger.info("Text extraction yielded little text, trying OCR...")
            try:
                text = self.ocr_handler.pdf_to_text_ocr(pdf_path)

                if len(text.strip()) >= self.min_text_length:
                    return text, 'ocr_used'
                else:
                    logger.warning("OCR also yielded little text")
                    return text, 'blank'

            except Exception as e:
                logger.error(f"OCR failed: {e}")
                return text, 'failed'
        else:
            if len(text.strip()) > 0:
                return text, 'success'
            else:
                return text, 'blank'

    def _extract_with_pdfplumber(self, pdf_path: Path) -> str:
        """Extract text using pdfplumber"""
        try:
            full_text = []

            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        full_text.append(text)

            return '\n\n'.join(full_text)

        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {e}")
            return ""
