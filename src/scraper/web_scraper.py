from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
import logging
import time
import shutil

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
        self._cached_meetings = None  # Cache all meetings after first load

    def setup_driver(self) -> webdriver.Chrome:
        """Initialize and configure Selenium WebDriver"""
        logger.info(f"Setting up {self.browser} WebDriver (headless={self.headless})")

        if self.browser == 'chrome':
            options = ChromeOptions()
            if self.headless:
                options.add_argument('--headless')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--disable-software-rasterizer')
            options.add_argument('--disable-extensions')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--lang=he')  # Hebrew language
            options.add_argument('--remote-debugging-port=9222')
            options.add_argument('--disable-blink-features=AutomationControlled')

            # Set user data dir to avoid profile issues
            options.add_argument('--user-data-dir=/tmp/chrome_profile')

            # Try to use chromium-browser if chrome not found
            chrome_path = shutil.which('google-chrome') or shutil.which('chromium-browser') or shutil.which('chromium')
            if chrome_path:
                options.binary_location = chrome_path
                logger.debug(f"Using browser: {chrome_path}")

            # Try to use system chromium-chromedriver first
            chromedriver_path = shutil.which('chromedriver') or shutil.which('chromium-chromedriver')

            if chromedriver_path:
                logger.debug(f"Using system chromedriver: {chromedriver_path}")
                service = ChromeService(executable_path=chromedriver_path)
            else:
                logger.debug("Using ChromeDriverManager to download driver")
                service = ChromeService(ChromeDriverManager(chrome_type='chromium').install())

            driver = webdriver.Chrome(service=service, options=options)
        elif self.browser == 'firefox':
            options = FirefoxOptions()
            if self.headless:
                options.add_argument('--headless')
            options.set_preference('intl.accept_languages', 'he')  # Hebrew language

            service = FirefoxService(GeckoDriverManager().install())
            driver = webdriver.Firefox(service=service, options=options)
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

        # Load meetings from website if not already cached
        # We cache from the earliest date requested, so we don't load all 188 pages
        if self._cached_meetings is None:
            logger.info(f"Cache is empty, loading meetings from website (stopping at {date_from.date()})...")
            self._load_all_meetings(earliest_date_needed=date_from)
        else:
            logger.info(f"Using cached meetings ({len(self._cached_meetings)} total)")

        # Filter cached meetings by date range and committee type
        results = self._filter_cached_meetings(date_from, date_to, committee_type)
        logger.info(f"Found {len(results)} meeting(s) matching criteria")
        return results

    def _load_all_meetings(self, earliest_date_needed: datetime = None):
        """
        Load meetings from the website once and cache them
        Stops when dates get older than earliest_date_needed to avoid loading all 188 pages
        """
        if not self.driver:
            self.setup_driver()

        try:
            # Navigate to search/results page
            logger.debug(f"Navigating to {self.base_url}")
            self.driver.get(self.base_url)
            time.sleep(3)  # Wait for page load

            # No CAPTCHA on this site
            logger.debug("Skipping CAPTCHA check (not present on this site)")

            # Wait for results table to load
            if not self.form_handler.wait_for_results(self.driver):
                logger.warning("No results table found or timeout waiting for results")
                self._cached_meetings = []
                return

            # Extract results, stopping when dates get too old
            # Don't filter by date_to (we want all newer dates), but stop at oldest date needed
            logger.info(f"Extracting meetings from website (stopping at dates older than {earliest_date_needed.date() if earliest_date_needed else 'N/A'})...")
            self._cached_meetings = self.extract_results(date_from=earliest_date_needed, date_to=None)
            logger.info(f"Cached {len(self._cached_meetings)} total meetings")

        except Exception as e:
            logger.error(f"Error loading all meetings: {e}")
            self._cached_meetings = []
            raise

    def _filter_cached_meetings(self, date_from: datetime, date_to: datetime,
                                committee_type: str) -> List[MeetingResult]:
        """Filter cached meetings by date range and committee type"""
        if not self._cached_meetings:
            return []

        filtered = []
        for meeting in self._cached_meetings:
            # Filter by date range
            if date_from and meeting.meeting_date < date_from:
                continue
            if date_to and meeting.meeting_date > date_to:
                continue

            # Filter by committee type (if specified and not empty)
            if committee_type and committee_type != 'הכול':
                if committee_type not in meeting.committee_type:
                    continue

            filtered.append(meeting)

        logger.debug(f"Filtered {len(filtered)} meetings from cache")
        return filtered

    def extract_results(self, date_from: datetime = None, date_to: datetime = None) -> List[MeetingResult]:
        """
        Extract meeting results by clicking through pages (in reverse chronological order)
        Stops when all dates on a page are older than date_from

        Args:
            date_from: Filter meetings from this date (inclusive) - None means no filter
            date_to: Filter meetings to this date (inclusive) - None means no filter
        """
        logger.info("Extracting meetings by paginating through pages...")
        all_results = []
        page_num = 1

        try:
            while True:
                logger.debug(f"Processing page {page_num}")

                # Extract results from current page and check if dates are getting too old
                page_results, all_dates_older = self._extract_page_with_date_check(date_from, date_to)
                all_results.extend(page_results)

                logger.debug(f"Extracted {len(page_results)} results from page {page_num}")

                # STOP if all dates on this page are older than date_from
                # (pages are in reverse chronological order, so we've passed our range)
                if date_from and all_dates_older:
                    logger.info(f"All dates on page {page_num} are older than {date_from.date()}, stopping pagination")
                    break

                # Try to click next page button
                if not self._click_next_page():
                    logger.info(f"No more pages available, total pages processed: {page_num}")
                    break

                page_num += 1
                time.sleep(2)  # Wait for page to load

        except Exception as e:
            logger.error(f"Error during pagination: {e}")

        logger.info(f"Total results extracted: {len(all_results)} from {page_num} pages")
        return all_results

    def _extract_page_with_date_check(self, date_from: datetime = None, date_to: datetime = None) -> tuple[List[MeetingResult], bool]:
        """
        Extract results from current page and check if all dates are older than date_from

        Returns:
            (results, all_dates_older) - filtered results and whether all dates are older than date_from
        """
        results = []
        all_dates_on_page = []

        try:
            # Find table - look for table containing "תאריך" header
            tables = self.driver.find_elements(By.TAG_NAME, 'table')

            target_table = None
            date_column_index = None

            # Find the table with "תאריך" column
            for table in tables:
                try:
                    headers = table.find_elements(By.TAG_NAME, 'th')
                    for idx, header in enumerate(headers):
                        if 'תאריך' in header.text:
                            target_table = table
                            date_column_index = idx
                            logger.debug(f"Found date column at index {idx}")
                            break
                    if target_table:
                        break
                except:
                    continue

            if not target_table:
                logger.warning("Could not find table with 'תאריך' column")
                return results, False

            # Extract rows from tbody
            tbody = target_table.find_element(By.TAG_NAME, 'tbody')
            rows = tbody.find_elements(By.TAG_NAME, 'tr')

            logger.debug(f"Found {len(rows)} rows on page")

            for row in rows:
                try:
                    cells = row.find_elements(By.TAG_NAME, 'td')

                    if len(cells) <= date_column_index:
                        continue

                    # Extract date from the identified column
                    meeting_date_str = cells[date_column_index].text.strip()

                    if not meeting_date_str:
                        continue

                    # Parse date (format: DD/MM/YYYY)
                    try:
                        meeting_date = datetime.strptime(meeting_date_str, '%d/%m/%Y')
                    except ValueError:
                        try:
                            meeting_date = datetime.strptime(meeting_date_str, '%d.%m.%Y')
                        except ValueError:
                            logger.debug(f"Could not parse date: {meeting_date_str}")
                            continue

                    # Track all dates for the "all_dates_older" check
                    all_dates_on_page.append(meeting_date)

                    # Filter by date range
                    if date_from and meeting_date < date_from:
                        logger.debug(f"Date {meeting_date.date()} is older than {date_from.date()}, skipping")
                        continue
                    if date_to and meeting_date > date_to:
                        logger.debug(f"Date {meeting_date.date()} is newer than {date_to.date()}, skipping")
                        continue

                    # Extract other data from the row
                    meeting_number = ""
                    committee_type = ""
                    protocol_url = ""

                    # Try to find meeting number
                    for cell in cells[:min(5, len(cells))]:
                        text = cell.text.strip()
                        if text and ('/' in text or text.isdigit()):
                            meeting_number = text
                            break

                    # Find PDF link in the row
                    try:
                        pdf_links = row.find_elements(By.TAG_NAME, 'a')
                        for link in pdf_links:
                            href = link.get_attribute('href')
                            if href and ('.pdf' in href.lower() or 'protocol' in href.lower()):
                                protocol_url = href
                                break
                    except:
                        pass

                    if not meeting_number:
                        meeting_number = meeting_date.strftime('%d/%m/%Y')

                    if not protocol_url:
                        try:
                            detail_links = row.find_elements(By.TAG_NAME, 'a')
                            if detail_links:
                                protocol_url = detail_links[0].get_attribute('href')
                        except:
                            pass

                    # Extract committee type
                    for cell in cells:
                        text = cell.text.strip()
                        if any(keyword in text for keyword in ['ועדה', 'משנה', 'ערר', 'רישוי']):
                            committee_type = text
                            break

                    if not protocol_url:
                        logger.debug(f"No PDF link found for meeting {meeting_number} on {meeting_date.date()}")
                        protocol_url = f"NO_LINK_{meeting_number}"

                    result = MeetingResult(
                        meeting_date=meeting_date,
                        meeting_number=meeting_number,
                        committee_type=committee_type or "לא צוין",
                        protocol_url=protocol_url
                    )
                    results.append(result)
                    logger.debug(f"Extracted: {meeting_number} on {meeting_date.date()} | URL: {protocol_url}")

                except Exception as e:
                    logger.debug(f"Error extracting row: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error extracting page results: {e}")

        # Check if all dates on this page are older than date_from
        all_dates_older = False
        if date_from and all_dates_on_page:
            all_dates_older = all(date < date_from for date in all_dates_on_page)
            if all_dates_older:
                logger.debug(f"All {len(all_dates_on_page)} dates on page are older than {date_from.date()}")

        return results, all_dates_older

    def _extract_all_results(self, date_from: datetime = None, date_to: datetime = None) -> List[MeetingResult]:
        """
        Extract all results from the fully loaded page

        Args:
            date_from: Filter meetings from this date (inclusive)
            date_to: Filter meetings to this date (inclusive)

        Returns:
            List of MeetingResult objects
        """
        results = []

        try:
            # Find table - look for table containing "תאריך" header
            tables = self.driver.find_elements(By.TAG_NAME, 'table')

            target_table = None
            date_column_index = None

            # Find the table with "תאריך" column
            for table in tables:
                try:
                    headers = table.find_elements(By.TAG_NAME, 'th')
                    for idx, header in enumerate(headers):
                        if 'תאריך' in header.text:
                            target_table = table
                            date_column_index = idx
                            logger.debug(f"Found date column at index {idx}")
                            break
                    if target_table:
                        break
                except:
                    continue

            if not target_table:
                logger.warning("Could not find table with 'תאריך' column")
                return results

            # Extract ALL rows from tbody
            tbody = target_table.find_element(By.TAG_NAME, 'tbody')
            rows = tbody.find_elements(By.TAG_NAME, 'tr')

            logger.info(f"Found {len(rows)} total rows in table")

            for row in rows:
                try:
                    cells = row.find_elements(By.TAG_NAME, 'td')

                    if len(cells) <= date_column_index:
                        continue

                    # Extract date from the identified column
                    meeting_date_str = cells[date_column_index].text.strip()

                    if not meeting_date_str:
                        continue

                    # Parse date (format: DD/MM/YYYY)
                    try:
                        meeting_date = datetime.strptime(meeting_date_str, '%d/%m/%Y')
                    except ValueError:
                        # Try alternative format
                        try:
                            meeting_date = datetime.strptime(meeting_date_str, '%d.%m.%Y')
                        except ValueError:
                            logger.debug(f"Could not parse date: {meeting_date_str}")
                            continue

                    # Filter by date range
                    if date_from and date_to:
                        if meeting_date < date_from or meeting_date > date_to:
                            continue

                    # Extract other data from the row
                    meeting_number = ""
                    committee_type = ""
                    protocol_url = ""

                    # Try to find meeting number (usually in first few columns)
                    for cell in cells[:min(5, len(cells))]:
                        text = cell.text.strip()
                        # Meeting numbers often have format like "1/2024" or just numbers
                        if text and ('/' in text or text.isdigit()):
                            meeting_number = text
                            break

                    # Find PDF link in the row
                    try:
                        pdf_links = row.find_elements(By.TAG_NAME, 'a')
                        for link in pdf_links:
                            href = link.get_attribute('href')
                            if href and ('.pdf' in href.lower() or 'protocol' in href.lower()):
                                protocol_url = href
                                break
                    except:
                        pass

                    # If no meeting number found, use date as identifier
                    if not meeting_number:
                        meeting_number = meeting_date.strftime('%d/%m/%Y')

                    # If no PDF link, try to get it from a details page
                    if not protocol_url:
                        try:
                            detail_links = row.find_elements(By.TAG_NAME, 'a')
                            if detail_links:
                                protocol_url = detail_links[0].get_attribute('href')
                        except:
                            pass

                    # Extract committee type from row if available
                    for cell in cells:
                        text = cell.text.strip()
                        if any(keyword in text for keyword in ['ועדה', 'משנה', 'ערר', 'רישוי']):
                            committee_type = text
                            break

                    if not protocol_url:
                        logger.debug(f"No PDF link found for meeting {meeting_number} on {meeting_date.date()}")
                        protocol_url = f"NO_LINK_{meeting_number}"

                    result = MeetingResult(
                        meeting_date=meeting_date,
                        meeting_number=meeting_number,
                        committee_type=committee_type or "לא צוין",
                        protocol_url=protocol_url
                    )
                    results.append(result)
                    logger.debug(f"Extracted: {meeting_number} on {meeting_date.date()} | URL: {protocol_url}")

                except Exception as e:
                    logger.debug(f"Error extracting row: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error extracting results: {e}")

        return results

    def _extract_page_results(self, date_from: datetime = None, date_to: datetime = None) -> tuple[List[MeetingResult], bool, bool]:
        """
        Extract results from current page

        Returns:
            (results_list, dates_in_range, all_dates_older) - list of results, whether any dates were in range, and whether all dates are older than date_from
        """
        results = []
        dates_in_range = False
        all_dates_on_page = []  # Track all dates found on this page

        try:
            # Find table - look for table containing "תאריך" header
            tables = self.driver.find_elements(By.TAG_NAME, 'table')

            target_table = None
            date_column_index = None

            # Find the table with "תאריך" column
            for table in tables:
                try:
                    headers = table.find_elements(By.TAG_NAME, 'th')
                    for idx, header in enumerate(headers):
                        if 'תאריך' in header.text:
                            target_table = table
                            date_column_index = idx
                            logger.debug(f"Found date column at index {idx}")
                            break
                    if target_table:
                        break
                except:
                    continue

            if not target_table:
                logger.warning("Could not find table with 'תאריך' column")
                return results, dates_in_range, False

            # Extract rows from tbody
            tbody = target_table.find_element(By.TAG_NAME, 'tbody')
            rows = tbody.find_elements(By.TAG_NAME, 'tr')

            logger.debug(f"Found {len(rows)} rows in table")

            for row in rows:
                try:
                    cells = row.find_elements(By.TAG_NAME, 'td')

                    if len(cells) <= date_column_index:
                        continue

                    # Extract date from the identified column
                    meeting_date_str = cells[date_column_index].text.strip()

                    if not meeting_date_str:
                        continue

                    # Parse date (format: DD/MM/YYYY)
                    try:
                        meeting_date = datetime.strptime(meeting_date_str, '%d/%m/%Y')
                    except ValueError:
                        # Try alternative format
                        try:
                            meeting_date = datetime.strptime(meeting_date_str, '%d.%m.%Y')
                        except ValueError:
                            logger.warning(f"Could not parse date: {meeting_date_str}")
                            continue

                    # Track this date for pagination logic
                    all_dates_on_page.append(meeting_date)

                    # Check if date is in range
                    if date_from and date_to:
                        if meeting_date < date_from or meeting_date > date_to:
                            logger.debug(f"Date {meeting_date.date()} out of range, skipping")
                            continue
                        dates_in_range = True

                    # Extract other data from the row
                    # Look for meeting number and PDF link
                    meeting_number = ""
                    committee_type = ""
                    protocol_url = ""

                    # Try to find meeting number (usually in first few columns)
                    for cell in cells[:min(5, len(cells))]:
                        text = cell.text.strip()
                        # Meeting numbers often have format like "1/2024" or just numbers
                        if text and ('/' in text or text.isdigit()):
                            meeting_number = text
                            break

                    # Find PDF link in the row
                    try:
                        pdf_links = row.find_elements(By.TAG_NAME, 'a')
                        for link in pdf_links:
                            href = link.get_attribute('href')
                            if href and ('.pdf' in href.lower() or 'protocol' in href.lower()):
                                protocol_url = href
                                break
                    except:
                        pass

                    # If no meeting number found, use date as identifier
                    if not meeting_number:
                        meeting_number = meeting_date.strftime('%d/%m/%Y')

                    # If no PDF link, try to get it from a details page
                    if not protocol_url:
                        # Some sites have a details link that leads to the PDF
                        try:
                            detail_links = row.find_elements(By.TAG_NAME, 'a')
                            if detail_links:
                                protocol_url = detail_links[0].get_attribute('href')
                        except:
                            pass

                    # Extract committee type from row if available
                    # Usually one of the cells contains committee name
                    for cell in cells:
                        text = cell.text.strip()
                        if any(keyword in text for keyword in ['ועדה', 'משנה', 'ערר', 'רישוי']):
                            committee_type = text
                            break

                    if not protocol_url:
                        logger.warning(f"No PDF link found for meeting {meeting_number} on {meeting_date.date()}")
                        # Still include it - we'll mark it in results
                        protocol_url = f"NO_LINK_{meeting_number}"

                    result = MeetingResult(
                        meeting_date=meeting_date,
                        meeting_number=meeting_number,
                        committee_type=committee_type or "לא צוין",
                        protocol_url=protocol_url
                    )
                    results.append(result)
                    logger.debug(f"Extracted: {meeting_number} on {meeting_date.date()} | URL: {protocol_url}")

                except Exception as e:
                    logger.debug(f"Error extracting row: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error extracting page results: {e}")

        # Check if all dates on this page are older than date_from
        all_dates_older = False
        if date_from and all_dates_on_page:
            all_dates_older = all(date < date_from for date in all_dates_on_page)
            if all_dates_older:
                logger.debug(f"All {len(all_dates_on_page)} dates on page are older than {date_from.date()}")

        return results, dates_in_range, all_dates_older

    def _click_next_page(self) -> bool:
        """
        Click the next page button

        Returns:
            True if successfully clicked, False if button not found or disabled
        """
        try:
            # Find next page button by the specific class
            next_button = self.driver.find_element(
                By.CSS_SELECTOR,
                'button.footable-page-link.next-page'
            )

            # Check if button is disabled
            if 'disabled' in next_button.get_attribute('class'):
                logger.debug("Next button is disabled")
                return False

            # Click the button
            next_button.click()
            logger.debug("Clicked next page button")
            return True

        except Exception as e:
            logger.debug(f"Could not click next button: {e}")
            return False

    def close(self):
        """Close the WebDriver"""
        if self.driver:
            logger.info("Closing WebDriver")
            self.driver.quit()
            self.driver = None
