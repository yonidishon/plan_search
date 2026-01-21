# Council Meeting Protocol Search Engine

## Project Overview

This tool searches council meeting protocol PDFs from the Hof HaCarmel planning committee website (https://hof.bartech-net.co.il) for specific strings and exports results to CSV/Excel format.

**Key Features:**
- ✅ Automated web scraping with Selenium
- ✅ **Smart pagination** through 100+ pages of results
- ✅ **Date range filtering** with automatic stopping when out of range
- ✅ PDF text extraction with OCR fallback for scanned documents
- ✅ Hebrew text support with proper UTF-8 encoding
- ✅ Parallel PDF processing for performance
- ✅ CSV/Excel output with match contexts
- ✅ Headless browser support with Chromium

**Target Directory:** `./`

**Status:** ✅ **FULLY WORKING** - Successfully tested with caching, smart pagination, and HTML/PDF handling

## Quick Start

### Basic Usage

```bash
cd plan_search
source /ssd/yonatan/venvs/plan_search/bin/activate

python search_protocols.py \
  --search "376" \
  --date-from "2024-01-01" \
  --date-to "2024-01-31" \
  --output results.csv \
  --verbose
```

### Latest Test Results (2026-01-21)

✅ **Test:** Search for "376" on 2025-03-03
- **Cached:** 37 meetings from 8 pages (stopped early when dates got too old)
- **Found:** 1 meeting on 2025-03-03
- **Content type:** HTML table page (not PDF)
- **Extracted:** 5,292 characters from HTML table
- **Matches:** 2 instances of "376" found
- **Context examples:**
  - "תכנית בינוי עתלית (384,376,400,362,משולב,בולני)"
  - "תוכנית: מכ/376"
- **Time:** ~15 seconds with caching

## Recent Updates (2026-01-21)

### ✅ Implemented Features

1. **Smart Caching System**
   - Meetings are cached in memory on first load
   - Subsequent searches reuse cached data (no re-scraping)
   - Pagination stops early when dates are out of range
   - Dramatically improves performance for multiple queries

2. **HTML Content Support**
   - Added `HTMLHandler` class to handle HTML meeting item pages
   - Extracts text from `<table>` element only (not entire page)
   - Avoids false positives from headers/footers
   - Uses BeautifulSoup4 for parsing

3. **Reverse Chronological Pagination Logic**
   - Pages ordered newest-first (page 1 = 2026, page 188 = historical)
   - Stops when ALL dates on page are older than search range
   - Efficient: Only loads necessary pages

4. **Updated Dependencies**
   - Added `beautifulsoup4` for HTML parsing
   - All dependencies in `requirements.txt`

### 🔧 Key Files Modified

- `src/scraper/web_scraper.py` - Added caching and smart pagination
- `src/pdf/html_handler.py` - New HTML content handler
- `src/main.py` - Updated to handle both HTML and PDF URLs
- `config/search_config.py` - Updated base URL to results page

## Prerequisites

- **Python 3.8+**
- **Chromium browser** (chromium-browser)
- **ChromeDriver** (chromium-chromedriver)
- **Tesseract OCR** (for scanned PDF processing)
- **Internet connection** (to access the council website)
- **BeautifulSoup4** (for HTML parsing)

## Setup Instructions

## How the System Works

### Key Features

1. **Smart Caching System**
   - Loads all meetings once on first search
   - Stops pagination when dates get older than earliest needed date
   - Reuses cached meetings for subsequent queries
   - Significantly reduces load time and website requests

2. **Reverse Chronological Pagination**
   - Pages are ordered newest-to-oldest (page 1 = newest, page 188+ = oldest)
   - Pagination stops when ALL dates on a page are older than search range
   - Example: Searching for Jan 2024 stops at page ~17 (when reaching Dec 2023)

3. **HTML and PDF Support**
   - Automatically detects whether URL points to HTML page or PDF
   - HTML: Extracts text from `<table>` element only (meeting items)
   - PDF: Downloads temporarily, extracts text with pdfplumber, uses OCR fallback if needed

### Caching Logic Flow

```
First search (e.g., date_from=2024-01-01):
  → Load and cache meetings from newest to oldest
  → Stop when ALL dates on page < 2024-01-01
  → Store in memory cache

Subsequent searches:
  → Check cache first
  → Filter cached meetings by new date range
  → No web scraping needed!
```

### Implementation Details

The scraper is in `./src/scraper/web_scraper.py`:

- `search_meetings()` - Main entry point, checks cache first
- `_load_all_meetings(earliest_date_needed)` - Caches meetings once
- `_filter_cached_meetings()` - Filters from cache for subsequent queries
- `extract_results(date_from, date_to)` - Paginate with early stopping
- `_extract_page_with_date_check()` - Returns `(results, all_dates_older)`
- `_click_next_page()` - Clicks next button (`button.footable-page-link.next-page`)

The HTML handler is in `./src/pdf/html_handler.py`:

- `fetch_and_extract_text(url)` - Fetches HTML and extracts table text only

### 1. Verify Directory Structure

The project structure should already be created. Verify it exists:

```bash
cd plan_search
ls -la
```

Expected structure:
```
plan_search/
├── config/
├── src/
│   ├── scraper/
│   ├── pdf/
│   ├── search/
│   ├── output/
│   └── utils/
├── tests/
│   └── fixtures/
└── examples/
```

### 2. Install System Dependencies

#### Tesseract OCR (Ubuntu/Debian)

```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-heb poppler-utils
```

#### Verify Tesseract Installation

```bash
tesseract --version
tesseract --list-langs | grep heb
```

### 3. Install Python Dependencies

Create `requirements.txt` (instructions below) and install:

```bash
cd plan_search
pip install -r requirements.txt
```

---

## Implementation Guide

Follow these steps in order to implement the complete search engine.

### Step 1: Create requirements.txt

Create the file with all required Python dependencies:

**File:** `./requirements.txt`

```
# Web Automation
selenium==4.15.2
webdriver-manager==4.0.1

# PDF Processing
pdfplumber==0.10.3
pytesseract==0.3.10
pdf2image==1.16.3
Pillow==10.1.0

# Data Processing and Output
pandas==2.1.3
openpyxl==3.1.2

# Utilities
requests==2.31.0
tqdm==4.66.1
tenacity==8.2.3
python-dateutil==2.8.2

# Testing
pytest==7.4.3
pytest-mock==3.12.0
responses==0.24.1
```

### Step 2: Configuration System

#### File: `./config/__init__.py`

```python
from .search_config import SearchConfig, ScraperConfig, PDFConfig

__all__ = ['SearchConfig', 'ScraperConfig', 'PDFConfig']
```

#### File: `./config/search_config.py`

```python
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List
import tempfile


@dataclass
class SearchConfig:
    """Main search configuration"""
    search_string: str
    date_from: datetime
    date_to: datetime
    committee_types: List[str]
    output_file: Path
    output_format: str = 'csv'  # 'csv' or 'excel'
    context_chars: int = 200  # Characters before/after match
    max_workers: int = 3  # Parallel PDF processing threads
    temp_dir: Path = field(default_factory=lambda: Path(tempfile.gettempdir()) / 'council_search')
    headless: bool = True  # Run browser in headless mode

    def __post_init__(self):
        if isinstance(self.output_file, str):
            self.output_file = Path(self.output_file)
        if isinstance(self.temp_dir, str):
            self.temp_dir = Path(self.temp_dir)
        if isinstance(self.date_from, str):
            self.date_from = datetime.fromisoformat(self.date_from)
        if isinstance(self.date_to, str):
            self.date_to = datetime.fromisoformat(self.date_to)


@dataclass
class ScraperConfig:
    """Web scraper settings"""
    base_url: str = 'https://hof.bartech-net.co.il/SearchMeetings'
    timeout: int = 30
    page_load_wait: int = 10
    browser: str = 'chrome'  # 'chrome' or 'firefox'
    captcha_timeout: int = 120  # Time to wait for manual CAPTCHA


@dataclass
class PDFConfig:
    """PDF processing settings"""
    use_ocr: bool = True  # Fallback to OCR if text extraction fails
    ocr_language: str = 'heb'  # Hebrew OCR
    min_text_length: int = 100  # Minimum chars to consider successful


# Committee type mappings (Hebrew names from website)
COMMITTEE_TYPES = {
    'all': 'הכול',
    'local': 'הועדה המקומית',
    'subcommittee': 'ועדת משנה',
    'appeals': 'ועדת ערר',
    'licensing': 'רשות רישוי מקומית'
}
```

#### File: `./config/example_config.json`

```json
{
  "search": {
    "search_string": "376",
    "date_from": "2020-01-01",
    "date_to": "2024-12-31",
    "committee_types": ["הועדה המקומית", "ועדת משנה"],
    "output_file": "./results.csv",
    "output_format": "excel",
    "context_chars": 200,
    "max_workers": 3,
    "headless": false
  },
  "scraper": {
    "base_url": "https://hof.bartech-net.co.il/SearchMeetings",
    "timeout": 30,
    "browser": "chrome"
  },
  "pdf": {
    "use_ocr": true,
    "ocr_language": "heb"
  }
}
```

### Step 3: Utility Modules

#### File: `./src/utils/__init__.py`

```python
from .logger import setup_logger
from .retry import retry_on_exception

__all__ = ['setup_logger', 'retry_on_exception']
```

#### File: `./src/utils/logger.py`

```python
import logging
import sys
from pathlib import Path


def setup_logger(name: str = 'council_search', log_file: Path = None, verbose: bool = False):
    """Setup logger with console and optional file output"""
    logger = logging.getLogger(name)

    # Set level
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)

    # Clear existing handlers
    logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG if verbose else logging.INFO)

    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
```

#### File: `./src/utils/retry.py`

```python
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import requests


def retry_on_exception(max_attempts=3):
    """Decorator for retrying functions with exponential backoff"""
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((requests.RequestException, ConnectionError)),
        reraise=True
    )
```

### Step 4: Web Scraper Module

#### File: `./src/scraper/__init__.py`

```python
from .web_scraper import CouncilWebScraper, MeetingResult
from .captcha_handler import ManualCaptchaHandler, CaptchaHandler

__all__ = ['CouncilWebScraper', 'MeetingResult', 'ManualCaptchaHandler', 'CaptchaHandler']
```

#### File: `./src/scraper/captcha_handler.py`

```python
from abc import ABC, abstractmethod
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import logging


logger = logging.getLogger('council_search.captcha')


class CaptchaHandler(ABC):
    """Abstract CAPTCHA handler interface"""

    @abstractmethod
    def solve_captcha(self, driver: webdriver.Chrome) -> bool:
        """Returns True if CAPTCHA solved successfully"""
        pass


class ManualCaptchaHandler(CaptchaHandler):
    """Prompts user to solve CAPTCHA manually"""

    def __init__(self, timeout: int = 120):
        self.timeout = timeout

    def solve_captcha(self, driver: webdriver.Chrome) -> bool:
        """Wait for user to manually solve CAPTCHA"""
        logger.warning("=" * 60)
        logger.warning("CAPTCHA DETECTED - MANUAL INTERVENTION REQUIRED")
        logger.warning("Please solve the CAPTCHA in the browser window")
        logger.warning(f"Waiting up to {self.timeout} seconds...")
        logger.warning("=" * 60)

        start_time = time.time()

        # Wait for CAPTCHA iframe to disappear or become invisible
        while time.time() - start_time < self.timeout:
            try:
                # Check if reCAPTCHA iframe is still present and visible
                captcha_frames = driver.find_elements(By.CSS_SELECTOR, 'iframe[src*="recaptcha"]')

                if not captcha_frames:
                    logger.info("CAPTCHA appears to be solved (no iframe found)")
                    time.sleep(2)  # Give it a moment to process
                    return True

                # Check if there's a response token (indicates successful solve)
                try:
                    response_element = driver.find_element(By.ID, 'g-recaptcha-response')
                    response_value = response_element.get_attribute('value')
                    if response_value and len(response_value) > 0:
                        logger.info("CAPTCHA solved successfully!")
                        time.sleep(1)
                        return True
                except:
                    pass

                time.sleep(2)  # Check every 2 seconds

            except Exception as e:
                logger.debug(f"Error checking CAPTCHA status: {e}")
                time.sleep(2)

        logger.error(f"CAPTCHA timeout after {self.timeout} seconds")
        return False


class AutoCaptchaHandler(CaptchaHandler):
    """Placeholder for automated CAPTCHA solving (e.g., 2captcha service)"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        logger.warning("AutoCaptchaHandler not implemented yet - using manual fallback")

    def solve_captcha(self, driver: webdriver.Chrome) -> bool:
        """Automated CAPTCHA solving - NOT IMPLEMENTED"""
        logger.error("Automated CAPTCHA solving not implemented")
        logger.info("Falling back to manual CAPTCHA handling")
        manual_handler = ManualCaptchaHandler()
        return manual_handler.solve_captcha(driver)
```

#### File: `./src/scraper/form_handler.py`

```python
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select
from datetime import datetime
import logging
import time


logger = logging.getLogger('council_search.form')


class FormHandler:
    """Handles form filling and submission"""

    def __init__(self, wait_timeout: int = 10):
        self.wait_timeout = wait_timeout

    def fill_date_range(self, driver: webdriver.Chrome, date_from: datetime, date_to: datetime):
        """Fill the date range fields in the search form"""
        logger.info(f"Filling date range: {date_from.strftime('%d/%m/%Y')} to {date_to.strftime('%d/%m/%Y')}")

        try:
            # Wait for form to be ready
            wait = WebDriverWait(driver, self.wait_timeout)

            # Find date input fields (adjust selectors based on actual website)
            # These are example selectors - may need to be updated after inspecting the actual form
            from_date_field = wait.until(
                EC.presence_of_element_located((By.ID, "fromDate"))
            )
            to_date_field = wait.until(
                EC.presence_of_element_located((By.ID, "toDate"))
            )

            # Clear and fill dates (format: DD/MM/YYYY for Hebrew sites)
            from_date_field.clear()
            from_date_field.send_keys(date_from.strftime('%d/%m/%Y'))

            to_date_field.clear()
            to_date_field.send_keys(date_to.strftime('%d/%m/%Y'))

            logger.debug("Date range filled successfully")

        except Exception as e:
            logger.error(f"Error filling date range: {e}")
            raise

    def select_committee_type(self, driver: webdriver.Chrome, committee_type: str):
        """Select committee type from dropdown"""
        logger.info(f"Selecting committee type: {committee_type}")

        try:
            wait = WebDriverWait(driver, self.wait_timeout)

            # Find the committee type dropdown (adjust selector as needed)
            committee_dropdown = wait.until(
                EC.presence_of_element_located((By.ID, "committeeType"))
            )

            select = Select(committee_dropdown)
            select.select_by_visible_text(committee_type)

            logger.debug(f"Committee type selected: {committee_type}")

        except Exception as e:
            logger.error(f"Error selecting committee type: {e}")
            raise

    def submit_search(self, driver: webdriver.Chrome):
        """Submit the search form"""
        logger.info("Submitting search form")

        try:
            wait = WebDriverWait(driver, self.wait_timeout)

            # Find and click the search button (Hebrew: "איתור")
            search_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'איתור')]"))
            )
            search_button.click()

            # Wait a moment for the request to process
            time.sleep(2)

            logger.debug("Search form submitted")

        except Exception as e:
            logger.error(f"Error submitting search form: {e}")
            raise

    def wait_for_results(self, driver: webdriver.Chrome) -> bool:
        """Wait for search results to load"""
        logger.info("Waiting for search results...")

        try:
            wait = WebDriverWait(driver, self.wait_timeout)

            # Wait for results table or "no results" message
            wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, "results-table"))
            )

            logger.info("Search results loaded")
            return True

        except Exception as e:
            logger.warning(f"Timeout waiting for results: {e}")
            return False
```

#### File: `./src/scraper/web_scraper.py`

```python
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager
import logging
import time

from ..utils.logger import setup_logger
from .form_handler import FormHandler
from .captcha_handler import CaptchaHandler

logger = logging.getLogger('council_search.scraper')


@dataclass
class MeetingResult:
    """Data class for meeting search results"""
    meeting_date: datetime
    meeting_number: str
    committee_type: str
    protocol_url: str


class CouncilWebScraper:
    """Main web scraping orchestrator"""

    def __init__(self, base_url: str, captcha_handler: CaptchaHandler,
                 browser: str = 'chrome', headless: bool = True, timeout: int = 30):
        self.base_url = base_url
        self.captcha_handler = captcha_handler
        self.browser = browser
        self.headless = headless
        self.timeout = timeout
        self.driver = None
        self.form_handler = FormHandler(wait_timeout=timeout)

    def setup_driver(self) -> webdriver.Chrome:
        """Initialize and configure Selenium WebDriver"""
        logger.info(f"Setting up {self.browser} WebDriver (headless={self.headless})")

        if self.browser == 'chrome':
            options = Options()
            if self.headless:
                options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--lang=he')  # Hebrew language

            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=options)
        else:
            raise NotImplementedError(f"Browser '{self.browser}' not implemented")

        driver.set_page_load_timeout(self.timeout)
        self.driver = driver
        logger.info("WebDriver initialized successfully")
        return driver

    def detect_captcha(self) -> bool:
        """Check if reCAPTCHA is present on the page"""
        try:
            captcha_frames = self.driver.find_elements(By.CSS_SELECTOR, 'iframe[src*="recaptcha"]')
            if captcha_frames:
                logger.info("reCAPTCHA detected on page")
                return True
            return False
        except Exception as e:
            logger.debug(f"Error detecting CAPTCHA: {e}")
            return False

    def search_meetings(self, date_from: datetime, date_to: datetime,
                       committee_type: str) -> List[MeetingResult]:
        """Search for meetings within date range for specific committee type"""
        logger.info(f"Searching meetings: {committee_type} from {date_from.date()} to {date_to.date()}")

        if not self.driver:
            self.setup_driver()

        try:
            # Navigate to search page
            logger.debug(f"Navigating to {self.base_url}")
            self.driver.get(self.base_url)
            time.sleep(3)  # Wait for page load

            # Check for CAPTCHA
            if self.detect_captcha():
                # Switch to non-headless if in headless mode
                if self.headless:
                    logger.warning("CAPTCHA detected - browser must be visible")
                    self.close()
                    self.headless = False
                    self.setup_driver()
                    self.driver.get(self.base_url)
                    time.sleep(2)

                success = self.captcha_handler.solve_captcha(self.driver)
                if not success:
                    raise Exception("CAPTCHA solving failed or timed out")

            # Fill search form
            self.form_handler.select_committee_type(self.driver, committee_type)
            self.form_handler.fill_date_range(self.driver, date_from, date_to)
            self.form_handler.submit_search(self.driver)

            # Wait for results
            if not self.form_handler.wait_for_results(self.driver):
                logger.warning("No results or timeout waiting for results")
                return []

            # Extract results
            results = self.extract_results()
            logger.info(f"Found {len(results)} meeting(s)")
            return results

        except Exception as e:
            logger.error(f"Error during meeting search: {e}")
            raise

    def extract_results(self) -> List[MeetingResult]:
        """Extract meeting results from the results page"""
        logger.debug("Extracting meeting results from page")
        results = []

        try:
            # Find all result rows (adjust selectors based on actual website structure)
            # This is a placeholder implementation - actual selectors need to be determined
            # by inspecting the website's HTML structure

            result_rows = self.driver.find_elements(By.CSS_SELECTOR, 'table.results-table tbody tr')

            for row in result_rows:
                try:
                    # Extract meeting data from row
                    cells = row.find_elements(By.TAG_NAME, 'td')

                    if len(cells) >= 3:
                        # Adjust indices based on actual table structure
                        meeting_date_str = cells[0].text  # e.g., "15/05/2023"
                        meeting_number = cells[1].text
                        committee_type = cells[2].text

                        # Find PDF link
                        pdf_link = row.find_element(By.CSS_SELECTOR, 'a[href$=".pdf"]')
                        protocol_url = pdf_link.get_attribute('href')

                        # Parse date (DD/MM/YYYY format)
                        meeting_date = datetime.strptime(meeting_date_str, '%d/%m/%Y')

                        result = MeetingResult(
                            meeting_date=meeting_date,
                            meeting_number=meeting_number,
                            committee_type=committee_type,
                            protocol_url=protocol_url
                        )
                        results.append(result)
                        logger.debug(f"Extracted: {meeting_number} on {meeting_date.date()}")

                except Exception as e:
                    logger.warning(f"Error extracting row data: {e}")
                    continue

            # Handle pagination if present
            # TODO: Add pagination support if needed

        except Exception as e:
            logger.error(f"Error extracting results: {e}")

        return results

    def close(self):
        """Close the WebDriver"""
        if self.driver:
            logger.info("Closing WebDriver")
            self.driver.quit()
            self.driver = None
```

**Note:** The selectors in `form_handler.py` and `web_scraper.py` (like `By.ID, "fromDate"`) are placeholders. You'll need to inspect the actual website HTML to determine the correct element IDs, classes, and XPath expressions.

### Step 5: PDF Processing Module

#### File: `./src/pdf/__init__.py`

```python
from .pdf_downloader import PDFDownloader
from .pdf_extractor import PDFTextExtractor
from .ocr_handler import OCRHandler

__all__ = ['PDFDownloader', 'PDFTextExtractor', 'OCRHandler']
```

#### File: `./src/pdf/pdf_downloader.py`

```python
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
```

#### File: `./src/pdf/ocr_handler.py`

```python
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
```

#### File: `./src/pdf/pdf_extractor.py`

```python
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
```

### Step 6: Search Module

#### File: `./src/search/__init__.py`

```python
from .text_searcher import TextSearcher, SearchMatch
from .hebrew_utils import normalize_hebrew_text

__all__ = ['TextSearcher', 'SearchMatch', 'normalize_hebrew_text']
```

#### File: `./src/search/hebrew_utils.py`

```python
import re
import unicodedata


def normalize_hebrew_text(text: str) -> str:
    """Normalize Hebrew text for searching"""
    # Remove nikud (diacritical marks)
    text = ''.join(char for char in text if unicodedata.category(char) != 'Mn')

    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text)

    # Remove zero-width characters
    text = text.replace('\u200b', '')  # Zero-width space
    text = text.replace('\u200c', '')  # Zero-width non-joiner
    text = text.replace('\u200d', '')  # Zero-width joiner

    return text.strip()


def is_hebrew(text: str) -> bool:
    """Check if text contains Hebrew characters"""
    hebrew_pattern = re.compile(r'[\u0590-\u05FF]')
    return bool(hebrew_pattern.search(text))
```

#### File: `./src/search/text_searcher.py`

```python
from dataclasses import dataclass
from typing import List
import logging
import re
from .hebrew_utils import normalize_hebrew_text

logger = logging.getLogger('council_search.search')


@dataclass
class SearchMatch:
    """Represents a single match with context"""
    position: int
    context: str
    match_text: str


class TextSearcher:
    """Searches text and extracts context"""

    def __init__(self, context_chars: int = 200):
        self.context_chars = context_chars

    def search_with_context(self, text: str, search_string: str) -> List[SearchMatch]:
        """
        Search for string in text and extract context around matches

        Args:
            text: The text to search in
            search_string: The string to search for

        Returns:
            List of SearchMatch objects with context
        """
        # Normalize both text and search string for better matching
        normalized_text = normalize_hebrew_text(text)
        normalized_search = normalize_hebrew_text(search_string)

        matches = []

        # Case-insensitive search
        pattern = re.compile(re.escape(normalized_search), re.IGNORECASE)

        for match in pattern.finditer(normalized_text):
            position = match.start()

            # Extract context before and after
            start = max(0, position - self.context_chars)
            end = min(len(normalized_text), position + len(normalized_search) + self.context_chars)

            context = normalized_text[start:end]

            # Add ellipsis if we're not at the start/end of the text
            if start > 0:
                context = '...' + context
            if end < len(normalized_text):
                context = context + '...'

            search_match = SearchMatch(
                position=position,
                context=context,
                match_text=match.group()
            )
            matches.append(search_match)

            logger.debug(f"Match found at position {position}")

        logger.info(f"Found {len(matches)} match(es) for '{search_string}'")
        return matches
```

### Step 7: Output Module

#### File: `./src/output/__init__.py`

```python
from .csv_exporter import CSVExporter, ProtocolSearchResult

__all__ = ['CSVExporter', 'ProtocolSearchResult']
```

#### File: `./src/output/csv_exporter.py`

```python
from dataclasses import dataclass
from pathlib import Path
from typing import List
from datetime import datetime
import pandas as pd
import logging

logger = logging.getLogger('council_search.output')


@dataclass
class ProtocolSearchResult:
    """Result from searching a single protocol"""
    meeting_date: str
    meeting_number: str
    committee_type: str
    protocol_url: str
    matches_found: int
    context_snippets: str
    extraction_status: str
    search_timestamp: str


class CSVExporter:
    """Exports search results to CSV/Excel"""

    def export(self, results: List[ProtocolSearchResult], output_path: Path,
               format: str = 'csv', search_string: str = None):
        """
        Export results to CSV or Excel

        Args:
            results: List of search results
            output_path: Output file path
            format: 'csv' or 'excel'
            search_string: The search string (for metadata)
        """
        logger.info(f"Exporting {len(results)} results to {output_path}")

        if not results:
            logger.warning("No results to export")
            self._create_empty_file(output_path, format, search_string)
            return

        # Convert to DataFrame
        df = pd.DataFrame([
            {
                'meeting_date': r.meeting_date,
                'meeting_number': r.meeting_number,
                'committee_type': r.committee_type,
                'protocol_url': r.protocol_url,
                'matches_found': r.matches_found,
                'match_contexts': r.context_snippets,
                'extraction_status': r.extraction_status,
                'search_timestamp': r.search_timestamp
            }
            for r in results
        ])

        # Sort by date (newest first)
        df['meeting_date'] = pd.to_datetime(df['meeting_date'])
        df = df.sort_values('meeting_date', ascending=False)
        df['meeting_date'] = df['meeting_date'].dt.strftime('%Y-%m-%d')

        # Export based on format
        if format == 'excel':
            self._export_excel(df, output_path, search_string)
        else:
            self._export_csv(df, output_path)

        logger.info(f"Export completed successfully: {output_path}")

    def _export_csv(self, df: pd.DataFrame, output_path: Path):
        """Export to CSV with UTF-8 BOM for Excel compatibility"""
        df.to_csv(
            output_path,
            index=False,
            encoding='utf-8-sig',  # UTF-8 with BOM for Excel
        )

    def _export_excel(self, df: pd.DataFrame, output_path: Path, search_string: str = None):
        """Export to Excel with formatting"""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Write results
            df.to_excel(writer, sheet_name='Results', index=False)

            # Auto-adjust column widths
            worksheet = writer.sheets['Results']
            for idx, col in enumerate(df.columns):
                max_length = max(
                    df[col].astype(str).apply(len).max(),
                    len(col)
                ) + 2
                worksheet.column_dimensions[chr(65 + idx)].width = min(max_length, 50)

            # Add search parameters sheet
            if search_string:
                params_df = pd.DataFrame({
                    'Parameter': ['Search String', 'Total Results', 'Export Time'],
                    'Value': [
                        search_string,
                        len(df),
                        datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    ]
                })
                params_df.to_excel(writer, sheet_name='Search Parameters', index=False)

    def _create_empty_file(self, output_path: Path, format: str, search_string: str = None):
        """Create empty results file"""
        empty_df = pd.DataFrame(columns=[
            'meeting_date', 'meeting_number', 'committee_type', 'protocol_url',
            'matches_found', 'match_contexts', 'extraction_status', 'search_timestamp'
        ])

        if format == 'excel':
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                empty_df.to_excel(writer, sheet_name='Results', index=False)

                params_df = pd.DataFrame({
                    'Parameter': ['Search String', 'Total Results'],
                    'Value': [search_string or 'N/A', 0]
                })
                params_df.to_excel(writer, sheet_name='Search Parameters', index=False)
        else:
            empty_df.to_csv(output_path, index=False, encoding='utf-8-sig')
```

### Step 8: Main Orchestrator

#### File: `./src/__init__.py`

```python
# Main package
```

#### File: `./src/main.py`

```python
#!/usr/bin/env python3
"""
Council Meeting Protocol Search Engine

Search for specific strings in council meeting protocol PDFs
"""
import argparse
import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import logging

from config.search_config import SearchConfig, ScraperConfig, PDFConfig, COMMITTEE_TYPES
from src.utils.logger import setup_logger
from src.scraper import CouncilWebScraper, ManualCaptchaHandler, MeetingResult
from src.pdf import PDFDownloader, PDFTextExtractor
from src.search import TextSearcher
from src.output import CSVExporter, ProtocolSearchResult


logger = logging.getLogger('council_search.main')


class ProtocolSearchOrchestrator:
    """Main application orchestrator"""

    def __init__(self, search_config: SearchConfig, scraper_config: ScraperConfig,
                 pdf_config: PDFConfig):
        self.search_config = search_config
        self.scraper_config = scraper_config
        self.pdf_config = pdf_config

        # Initialize components
        self.captcha_handler = ManualCaptchaHandler(timeout=scraper_config.captcha_timeout)
        self.scraper = CouncilWebScraper(
            base_url=scraper_config.base_url,
            captcha_handler=self.captcha_handler,
            browser=scraper_config.browser,
            headless=search_config.headless,
            timeout=scraper_config.timeout
        )
        self.pdf_downloader = PDFDownloader(
            temp_dir=search_config.temp_dir,
            timeout=scraper_config.timeout
        )
        self.pdf_extractor = PDFTextExtractor(
            use_ocr=pdf_config.use_ocr,
            ocr_language=pdf_config.ocr_language,
            min_text_length=pdf_config.min_text_length
        )
        self.text_searcher = TextSearcher(context_chars=search_config.context_chars)
        self.csv_exporter = CSVExporter()

    def run(self) -> List[ProtocolSearchResult]:
        """Run the complete search workflow"""
        logger.info("=" * 70)
        logger.info("Council Meeting Protocol Search Engine")
        logger.info("=" * 70)
        logger.info(f"Search string: '{self.search_config.search_string}'")
        logger.info(f"Date range: {self.search_config.date_from.date()} to {self.search_config.date_to.date()}")
        logger.info(f"Committee types: {', '.join(self.search_config.committee_types)}")
        logger.info("=" * 70)

        try:
            # Step 1: Search for meetings
            meetings = self._search_all_meetings()

            if not meetings:
                logger.warning("No meetings found matching criteria")
                return []

            # Step 2: Process PDFs and search
            results = self._process_pdfs_parallel(meetings)

            # Step 3: Export results
            self._export_results(results)

            # Step 4: Summary
            self._print_summary(results)

            return results

        finally:
            # Cleanup
            self._cleanup()

    def _search_all_meetings(self) -> List[MeetingResult]:
        """Search for all meetings across date range and committee types"""
        logger.info("Searching for meetings...")

        all_meetings = []

        # Split date range into yearly chunks
        year_ranges = self._get_yearly_chunks()

        # Search for each committee type and year
        total_searches = len(self.search_config.committee_types) * len(year_ranges)

        with tqdm(total=total_searches, desc="Searching meetings") as pbar:
            for committee_type in self.search_config.committee_types:
                for date_from, date_to in year_ranges:
                    try:
                        meetings = self.scraper.search_meetings(
                            date_from=date_from,
                            date_to=date_to,
                            committee_type=committee_type
                        )
                        all_meetings.extend(meetings)
                        pbar.set_postfix({'found': len(all_meetings)})

                    except Exception as e:
                        logger.error(f"Error searching {committee_type} {date_from.year}: {e}")

                    pbar.update(1)

        logger.info(f"Total meetings found: {len(all_meetings)}")
        return all_meetings

    def _get_yearly_chunks(self) -> List[tuple]:
        """Split date range into yearly chunks"""
        chunks = []
        current_year = self.search_config.date_from.year
        end_year = self.search_config.date_to.year

        while current_year <= end_year:
            year_start = datetime(current_year, 1, 1)
            year_end = datetime(current_year, 12, 31)

            # Adjust for first and last year
            if current_year == self.search_config.date_from.year:
                year_start = self.search_config.date_from
            if current_year == self.search_config.date_to.year:
                year_end = self.search_config.date_to

            chunks.append((year_start, year_end))
            current_year += 1

        return chunks

    def _process_pdfs_parallel(self, meetings: List[MeetingResult]) -> List[ProtocolSearchResult]:
        """Process PDFs in parallel and search for string"""
        logger.info(f"Processing {len(meetings)} PDFs...")

        results = []

        with ThreadPoolExecutor(max_workers=self.search_config.max_workers) as executor:
            # Submit all tasks
            future_to_meeting = {
                executor.submit(self._process_single_pdf, meeting): meeting
                for meeting in meetings
            }

            # Process completed tasks with progress bar
            with tqdm(total=len(meetings), desc="Processing PDFs") as pbar:
                for future in as_completed(future_to_meeting):
                    result = future.result()
                    if result:
                        results.append(result)
                    pbar.update(1)

        logger.info(f"Processed {len(results)} PDFs with matches")
        return results

    def _process_single_pdf(self, meeting: MeetingResult) -> ProtocolSearchResult:
        """Process a single PDF: download, extract, search"""
        try:
            # Download PDF
            pdf_path = self.pdf_downloader.download_pdf(
                url=meeting.protocol_url,
                filename=f"{meeting.meeting_number.replace('/', '_')}.pdf"
            )

            try:
                # Extract text
                text, extraction_status = self.pdf_extractor.extract_text(pdf_path)

                # Search for string
                matches = self.text_searcher.search_with_context(
                    text=text,
                    search_string=self.search_config.search_string
                )

                # Only return results with matches
                if matches:
                    context_snippets = ' ||| '.join([m.context for m in matches])

                    return ProtocolSearchResult(
                        meeting_date=meeting.meeting_date.strftime('%Y-%m-%d'),
                        meeting_number=meeting.meeting_number,
                        committee_type=meeting.committee_type,
                        protocol_url=meeting.protocol_url,
                        matches_found=len(matches),
                        context_snippets=context_snippets,
                        extraction_status=extraction_status,
                        search_timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    )

            finally:
                # Always delete temp file
                if pdf_path.exists():
                    pdf_path.unlink()

        except Exception as e:
            logger.warning(f"Error processing {meeting.meeting_number}: {e}")
            return None

    def _export_results(self, results: List[ProtocolSearchResult]):
        """Export results to CSV/Excel"""
        logger.info(f"Exporting results to {self.search_config.output_file}")

        self.csv_exporter.export(
            results=results,
            output_path=self.search_config.output_file,
            format=self.search_config.output_format,
            search_string=self.search_config.search_string
        )

    def _print_summary(self, results: List[ProtocolSearchResult]):
        """Print summary statistics"""
        logger.info("=" * 70)
        logger.info("SEARCH SUMMARY")
        logger.info("=" * 70)
        logger.info(f"Total meetings with matches: {len(results)}")

        if results:
            total_matches = sum(r.matches_found for r in results)
            logger.info(f"Total matches found: {total_matches}")

            # Status breakdown
            status_counts = {}
            for r in results:
                status_counts[r.extraction_status] = status_counts.get(r.extraction_status, 0) + 1

            logger.info("Extraction status:")
            for status, count in status_counts.items():
                logger.info(f"  {status}: {count}")

        logger.info(f"Results saved to: {self.search_config.output_file}")
        logger.info("=" * 70)

    def _cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up...")
        self.scraper.close()
        self.pdf_downloader.cleanup_temp_files()


def parse_arguments():
    """Parse command-line arguments"""
    parser = argparse.ArgumentParser(
        description='Search council meeting protocol PDFs for specific strings'
    )

    # Config file or individual args
    parser.add_argument('--config', type=str, help='Path to JSON config file')

    # Search parameters
    parser.add_argument('--search', type=str, help='String to search for')
    parser.add_argument('--date-from', type=str, help='Start date (YYYY-MM-DD)')
    parser.add_argument('--date-to', type=str, help='End date (YYYY-MM-DD)')
    parser.add_argument('--committee', type=str, action='append',
                       help='Committee type(s) in Hebrew (can specify multiple)')
    parser.add_argument('--output', type=str, help='Output file path')
    parser.add_argument('--format', type=str, choices=['csv', 'excel'],
                       default='csv', help='Output format')

    # Optional parameters
    parser.add_argument('--context', type=int, default=200,
                       help='Context characters before/after match (default: 200)')
    parser.add_argument('--workers', type=int, default=3,
                       help='Number of parallel workers (default: 3)')
    parser.add_argument('--no-headless', action='store_true',
                       help='Show browser window (useful for CAPTCHA)')
    parser.add_argument('--verbose', action='store_true',
                       help='Verbose logging')

    return parser.parse_args()


def load_config_from_file(config_path: str) -> tuple:
    """Load configuration from JSON file"""
    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)

    search_config = SearchConfig(**config_data.get('search', {}))
    scraper_config = ScraperConfig(**config_data.get('scraper', {}))
    pdf_config = PDFConfig(**config_data.get('pdf', {}))

    return search_config, scraper_config, pdf_config


def main():
    """Main entry point"""
    args = parse_arguments()

    # Setup logging
    setup_logger(verbose=args.verbose)

    try:
        # Load configuration
        if args.config:
            search_config, scraper_config, pdf_config = load_config_from_file(args.config)
        else:
            # Build config from arguments
            if not all([args.search, args.date_from, args.date_to, args.output]):
                logger.error("Must provide --search, --date-from, --date-to, and --output")
                sys.exit(1)

            committees = args.committee if args.committee else [COMMITTEE_TYPES['local']]

            search_config = SearchConfig(
                search_string=args.search,
                date_from=datetime.fromisoformat(args.date_from),
                date_to=datetime.fromisoformat(args.date_to),
                committee_types=committees,
                output_file=Path(args.output),
                output_format=args.format,
                context_chars=args.context,
                max_workers=args.workers,
                headless=not args.no_headless
            )
            scraper_config = ScraperConfig()
            pdf_config = PDFConfig()

        # Run search
        orchestrator = ProtocolSearchOrchestrator(search_config, scraper_config, pdf_config)
        results = orchestrator.run()

        sys.exit(0 if results else 1)

    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        sys.exit(130)
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
```

---

## Usage Examples

### Example 1: Basic Search

```bash
cd plan_search

python src/main.py \
  --search "376" \
  --date-from "2020-01-01" \
  --date-to "2024-12-31" \
  --output results.csv
```

### Example 2: With Configuration File

```bash
python src/main.py --config config/example_config.json
```

### Example 3: Search Specific Committee with Visible Browser

```bash
python src/main.py \
  --search "חניה" \
  --date-from "2023-01-01" \
  --date-to "2023-12-31" \
  --committee "הועדה המקומית" \
  --output parking_results.xlsx \
  --format excel \
  --no-headless
```

### Example 4: Adjust Context Size

```bash
python src/main.py \
  --search "376" \
  --date-from "2020" \
  --date-to "2024" \
  --output results.csv \
  --context 300 \
  --workers 5
```

---

## Troubleshooting

### Issue: CAPTCHA Not Solving

**Symptoms:** Browser hangs at CAPTCHA screen

**Solutions:**
1. Use `--no-headless` flag to see the browser
2. Manually solve the CAPTCHA when prompted
3. Check that you're within the 120-second timeout
4. Increase timeout in config: `"captcha_timeout": 300`

### Issue: PDF Extraction Failures

**Symptoms:** Many PDFs marked as "failed" or "blank"

**Solutions:**
1. Verify Tesseract is installed: `tesseract --version`
2. Install Hebrew language pack: `sudo apt-get install tesseract-ocr-heb`
3. Check PDF URLs are accessible manually
4. Enable verbose logging: `--verbose`

### Issue: Hebrew Encoding Problems

**Symptoms:** Garbled Hebrew text in CSV

**Solutions:**
1. Use Excel format instead: `--format excel`
2. Open CSV with UTF-8 encoding in Excel (Data > From Text/CSV)
3. Check that output files have UTF-8 BOM encoding

### Issue: WebDriver Errors

**Symptoms:** Selenium crashes or can't find browser

**Solutions:**
1. Update Chrome: `sudo apt-get update && sudo apt-get upgrade google-chrome-stable`
2. Clear webdriver cache: `rm -rf ~/.wdm/`
3. Try Firefox instead (requires implementation update)

### Issue: Website Structure Changed

**Symptoms:** Can't find form elements or extract results

**Solutions:**
1. Inspect the website HTML manually
2. Update selectors in `form_handler.py` and `web_scraper.py`
3. Look for element IDs, classes, or XPath in browser DevTools
4. Update extraction logic in `extract_results()` method

---

## Expected Output

### CSV File Format

```csv
meeting_date,meeting_number,committee_type,protocol_url,matches_found,match_contexts,extraction_status,search_timestamp
2023-05-15,23/2023,הועדה המקומית,https://hof.bartech-net.co.il/media/protocol_123.pdf,2,...נושא 376 לדיון... ||| ...החלטה בעניין 376...,success,2024-01-20 14:30:00
2023-03-10,18/2023,ועדת משנה,https://hof.bartech-net.co.il/media/protocol_118.pdf,1,...בקשה מספר 376...,ocr_used,2024-01-20 14:32:15
```

### Excel File Contents

**Sheet 1: Results**
- All meeting data with formatted columns
- Auto-fitted column widths
- Sortable by any column

**Sheet 2: Search Parameters**
- Search string used
- Total results found
- Export timestamp

---

## Testing the Implementation

### Step 1: Unit Tests for PDF Extraction

Create a simple test PDF first:

```bash
cd plan_search
echo "Test PDF content with 376" | ps2pdf - tests/fixtures/sample.pdf
```

Run PDF extraction test:

```python
from src.pdf import PDFTextExtractor
from pathlib import Path

extractor = PDFTextExtractor()
text, status = extractor.extract_text(Path('tests/fixtures/sample.pdf'))
print(f"Extracted {len(text)} chars, status: {status}")
```

### Step 2: Test Hebrew Text Search

```python
from src.search import TextSearcher

searcher = TextSearcher(context_chars=50)
text = "זהו טקסט עברי עם המספר 376 בתוכו"
matches = searcher.search_with_context(text, "376")

print(f"Found {len(matches)} matches")
for match in matches:
    print(f"Context: {match.context}")
```

### Step 3: Test Configuration Loading

```python
from config.search_config import SearchConfig
import json

with open('config/example_config.json', 'r') as f:
    config_data = json.load(f)

search_config = SearchConfig(**config_data['search'])
print(f"Search string: {search_config.search_string}")
print(f"Date range: {search_config.date_from} to {search_config.date_to}")
```

### Step 4: End-to-End Test (Limited Scope)

Test with a narrow date range first:

```bash
python src/main.py \
  --search "376" \
  --date-from "2024-01-01" \
  --date-to "2024-01-31" \
  --committee "הועדה המקומית" \
  --output test_results.csv \
  --no-headless \
  --verbose
```

Check the output:
```bash
cat test_results.csv
```

---

## Notes and Important Reminders

1. **Website Selectors:** The HTML selectors in `form_handler.py` and `web_scraper.py` are **PLACEHOLDERS**. You MUST inspect the actual website to find correct element IDs, classes, and structures.

2. **CAPTCHA Handling:** The first time you run the tool, be prepared to solve the CAPTCHA manually. Use `--no-headless` flag to see the browser.

3. **Rate Limiting:** The website may have rate limiting. Add delays between requests if needed.

4. **Large Date Ranges:** Searching many years may take hours. Start with a small date range for testing.

5. **Hebrew Text:** Ensure your terminal supports UTF-8 encoding to see Hebrew text properly.

6. **Temp Files:** PDFs are downloaded to the system temp directory (`council_search/` subdirectory) and deleted after processing. If the script crashes, clean up manually.

7. **Error Handling:** The tool continues even if some PDFs fail. Check the `extraction_status` column in results.

---

## Next Steps

1. **Inspect Website:** Visit https://hof.bartech-net.co.il/SearchMeetings and inspect the HTML to update selectors
2. **Test Components:** Run unit tests for each module before full integration
3. **Small Test Run:** Start with a 1-month date range to verify everything works
4. **Full Search:** Once verified, run full date range searches
5. **Optimization:** Add caching, better error handling, or resume functionality as needed

---

## Getting Help

If you encounter issues:

1. Enable verbose logging: `--verbose`
2. Check log output for specific errors
3. Test each component individually
4. Verify system dependencies (Tesseract, Chrome, Python packages)
5. Inspect website HTML for changes

Good luck with your implementation!
