#!/usr/bin/env python3
"""
Test script to diagnose browser/webdriver issues
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import shutil

print("=" * 60)
print("Browser/WebDriver Test Script")
print("=" * 60)

# Check what's available
print("\n1. Checking available browsers:")
chrome_path = shutil.which('google-chrome')
chromium_path = shutil.which('chromium-browser') or shutil.which('chromium')
firefox_path = shutil.which('firefox')

print(f"   google-chrome: {chrome_path or 'NOT FOUND'}")
print(f"   chromium: {chromium_path or 'NOT FOUND'}")
print(f"   firefox: {firefox_path or 'NOT FOUND'}")

print("\n2. Checking available drivers:")
chromedriver_path = shutil.which('chromedriver') or shutil.which('chromium-chromedriver')
geckodriver_path = shutil.which('geckodriver')

print(f"   chromedriver: {chromedriver_path or 'NOT FOUND'}")
print(f"   geckodriver: {geckodriver_path or 'NOT FOUND'}")

# Try Chromium
if chromium_path and chromedriver_path:
    print("\n3. Testing Chromium...")
    try:
        options = Options()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.binary_location = chromium_path

        service = Service(executable_path=chromedriver_path)
        driver = webdriver.Chrome(service=service, options=options)

        driver.get('https://www.google.com')
        print(f"   ✅ SUCCESS: Page title = {driver.title}")
        driver.quit()
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        print(f"\n   Detailed error:")
        import traceback
        traceback.print_exc()

# Try Firefox
if firefox_path and geckodriver_path:
    print("\n4. Testing Firefox...")
    try:
        from selenium.webdriver.firefox.service import Service as FirefoxService
        from selenium.webdriver.firefox.options import Options as FirefoxOptions

        options = FirefoxOptions()
        options.add_argument('--headless')

        service = FirefoxService(executable_path=geckodriver_path)
        driver = webdriver.Firefox(service=service, options=options)

        driver.get('https://www.google.com')
        print(f"   ✅ SUCCESS: Page title = {driver.title}")
        driver.quit()
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        print(f"\n   Detailed error:")
        import traceback
        traceback.print_exc()

print("\n" + "=" * 60)
print("Test complete!")
print("=" * 60)