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

            # Wait for table to load - look for any table element
            wait.until(
                EC.presence_of_element_located((By.TAG_NAME, "table"))
            )

            # Give it a moment for full content to load
            time.sleep(1)

            logger.info("Search results table loaded")
            return True

        except Exception as e:
            logger.warning(f"Timeout waiting for results: {e}")
            return False
