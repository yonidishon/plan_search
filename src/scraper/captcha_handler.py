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