"""Shared pytest fixtures for the AutoLink Selenium tests."""
import os

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

# Address of the deployed application. Jenkins passes it in; the default suits a manual run.
BASE_URL = os.environ.get("BASE_URL", "http://localhost:4000").rstrip("/")

# Where screenshots go. The reports folder is mounted from the Jenkins workspace.
SCREENSHOT_DIR = os.environ.get("SCREENSHOT_DIR", "reports/screenshots")

CHROME_BIN = os.environ.get("CHROME_BIN", "/usr/bin/chromium")
CHROMEDRIVER = os.environ.get("CHROMEDRIVER", "/usr/bin/chromedriver")


@pytest.fixture
def base_url():
    return BASE_URL


@pytest.fixture
def driver(request):
    """A fresh headless Chromium for every test, closed afterwards."""
    options = Options()
    options.binary_location = CHROME_BIN
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1366,900")
    options.add_argument("--user-data-dir=/tmp/chrome-profile-" + request.node.name)
    service_args = os.environ.get("CHROMEDRIVER_ARGS", "").split()
    drv = webdriver.Chrome(service=Service(CHROMEDRIVER, service_args=service_args), options=options)
    drv.implicitly_wait(0)
    yield drv
    # Keep a picture of the last screen of every test, passed or failed.
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    drv.save_screenshot(os.path.join(SCREENSHOT_DIR, request.node.name + ".png"))
    drv.quit()
