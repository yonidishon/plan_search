from pathlib import Path
import logging
import requests
from bs4 import BeautifulSoup
from ..utils.retry import retry_on_exception

logger = logging.getLogger('council_search.html')


class HTMLHandler:
    """Handles fetching and extracting text from HTML pages"""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    @retry_on_exception(max_attempts=3)
    def fetch_and_extract_text(self, url: str) -> tuple[str, str]:
        """
        Fetch HTML page and extract text content from table only

        Returns:
            (text, status) where status is 'success', 'failed', or 'blank'
        """
        logger.debug(f"Fetching HTML from: {url}")

        try:
            response = requests.get(url, timeout=self.timeout)
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')

            # Find the table element (look for table tag)
            table = soup.find('table')

            if not table:
                logger.warning("No table found in HTML page")
                return "", 'blank'

            # Remove script and style elements from table
            for script in table(["script", "style"]):
                script.decompose()

            # Get text from table only
            text = table.get_text(separator='\n', strip=True)

            if len(text.strip()) > 100:
                logger.debug(f"Successfully extracted {len(text)} characters from HTML table")
                return text, 'success'
            else:
                logger.warning("HTML table has little text content")
                return text, 'blank'

        except Exception as e:
            logger.error(f"Error fetching/parsing HTML: {e}")
            return "", 'failed'
