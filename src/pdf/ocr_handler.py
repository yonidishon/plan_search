from pathlib import Path
import logging
import pytesseract
from pdf2image import convert_from_path
from PIL import Image

logger = logging.getLogger('council_search.pdf.ocr')


class OCRHandler:
    """Handles OCR processing for scanned PDFs"""

    def __init__(self, language: str = 'heb'):
        self.language = language

    def pdf_to_text_ocr(self, pdf_path: Path) -> str:
        """Extract text from PDF using OCR"""
        logger.info(f"Running OCR on PDF: {pdf_path.name}")

        try:
            # Convert PDF pages to images
            logger.debug("Converting PDF to images...")
            images = convert_from_path(str(pdf_path))

            # Extract text from each page
            full_text = []
            for i, image in enumerate(images):
                logger.debug(f"Processing page {i+1}/{len(images)} with OCR")

                # Run tesseract OCR
                text = pytesseract.image_to_string(
                    image,
                    lang=self.language,
                    config='--psm 1'  # Automatic page segmentation with OSD
                )
                full_text.append(text)

            result = '\n\n'.join(full_text)
            logger.info(f"OCR completed: extracted {len(result)} characters from {len(images)} pages")
            return result

        except Exception as e:
            logger.error(f"OCR processing failed: {e}")
            raise
