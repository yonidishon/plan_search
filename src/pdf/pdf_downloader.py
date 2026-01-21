from pathlib import Path
import requests
import logging
from ..utils.retry import retry_on_exception

logger = logging.getLogger('council_search.pdf.downloader')


class PDFDownloader:
    """Manages PDF downloads with retry logic"""

    def __init__(self, temp_dir: Path, timeout: int = 30):
        self.temp_dir = temp_dir
        self.timeout = timeout
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    @retry_on_exception(max_attempts=3)
    def download_pdf(self, url: str, filename: str = None) -> Path:
        """Download PDF from URL to temp directory"""
        if not filename:
            filename = url.split('/')[-1]
            if not filename.endswith('.pdf'):
                filename += '.pdf'

        filepath = self.temp_dir / filename

        logger.debug(f"Downloading PDF: {url}")

        try:
            response = requests.get(url, timeout=self.timeout, stream=True)
            response.raise_for_status()

            # Write PDF to file
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            logger.debug(f"PDF downloaded successfully: {filepath}")
            return filepath

        except Exception as e:
            logger.error(f"Error downloading PDF from {url}: {e}")
            raise

    def cleanup_temp_files(self):
        """Remove all files from temp directory"""
        logger.info(f"Cleaning up temp directory: {self.temp_dir}")

        try:
            if self.temp_dir.exists():
                for file in self.temp_dir.glob('*'):
                    if file.is_file():
                        file.unlink()
                        logger.debug(f"Deleted: {file}")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")
