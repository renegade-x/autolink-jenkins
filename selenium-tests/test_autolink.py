"""Selenium tests for the deployed AutoLink web application.

Every test talks to the real deployment: the React page served by the app container,
which reads and writes the PostgreSQL database in the second container.
"""
import json
import time
import urllib.request

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

WAIT_SECONDS = 15
PASSWORD = "Selenium123"


def by_testid(testid):
    return (By.CSS_SELECTOR, f'[data-testid="{testid}"]')


def unique_email(prefix):
    """A new address on every run, so sign-up never clashes with an earlier test user."""
    return f"{prefix}.{int(time.time() * 1000)}@selenium.test"


def wait_for(driver, locator):
    return WebDriverWait(driver, WAIT_SECONDS).until(EC.visibility_of_element_located(locator))


def create_account_through_api(base_url, full_name, email):
    """Creates a customer with one HTTP request, so a login test does not depend on another test."""
    body = json.dumps(
        {"fullName": full_name, "email": email, "password": PASSWORD, "role": "customer"}
    ).encode()
    request = urllib.request.Request(
        base_url + "/api/auth/signup",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=WAIT_SECONDS) as response:
        assert response.status == 201


# Test 1: the application and its database are both up.
def test_api_reports_database_connected(driver, base_url):
    driver.get(base_url + "/api/ready")
    status = json.loads(driver.find_element(By.TAG_NAME, "body").text)
    assert status == {"status": "ok", "database": "ok"}


# Test 2: the home page loads in the browser.
def test_home_page_loads(driver, base_url):
    driver.get(base_url + "/")
    heading = wait_for(driver, (By.ID, "home-title"))
    assert driver.title == "AutoLink"
    assert heading.text.lower() == "the right car, the real price"
    assert wait_for(driver, by_testid("header-login")).is_displayed()


# Test 3: a visitor signs up; the new account is saved in PostgreSQL.
def test_signup_creates_account(driver, base_url):
    full_name = "Selenium Signup"
    driver.get(base_url + "/signup")
    wait_for(driver, by_testid("signup-form"))
    assert driver.title == "Sign up · AutoLink"

    driver.find_element(*by_testid("signup-full-name")).send_keys(full_name)
    driver.find_element(*by_testid("signup-email")).send_keys(unique_email("signup"))
    driver.find_element(*by_testid("signup-password")).send_keys(PASSWORD)
    driver.find_element(*by_testid("signup-submit")).click()

    # A new customer lands on the home page, signed in, with their name in the account menu.
    menu_button = wait_for(driver, by_testid("account-menu-button"))
    WebDriverWait(driver, WAIT_SECONDS).until(EC.url_to_be(base_url + "/"))
    assert full_name in menu_button.text


# Test 4: an existing user logs in; the password is checked against PostgreSQL.
def test_login_with_existing_account(driver, base_url):
    full_name = "Selenium Login"
    email = unique_email("login")
    create_account_through_api(base_url, full_name, email)

    driver.get(base_url + "/login")
    wait_for(driver, by_testid("login-form"))
    driver.find_element(*by_testid("login-email")).send_keys(email)
    driver.find_element(*by_testid("login-password")).send_keys(PASSWORD)
    driver.find_element(*by_testid("login-submit")).click()

    menu_button = wait_for(driver, by_testid("account-menu-button"))
    assert full_name in menu_button.text

    # The account menu shows the email stored for this user, and logging out works.
    menu_button.click()
    assert email in wait_for(driver, by_testid("account-menu")).text
    driver.find_element(*by_testid("account-menu-logout")).click()
    assert wait_for(driver, by_testid("header-login")).is_displayed()


# Test 5: a wrong password is refused with a clear message.
def test_login_with_wrong_password_is_refused(driver, base_url):
    driver.get(base_url + "/login")
    wait_for(driver, by_testid("login-form"))
    driver.find_element(*by_testid("login-email")).send_keys(unique_email("nobody"))
    driver.find_element(*by_testid("login-password")).send_keys("WrongPass1")
    driver.find_element(*by_testid("login-submit")).click()

    error = wait_for(driver, by_testid("login-error"))
    assert error.text.strip() != ""
    assert driver.current_url.startswith(base_url + "/login")
    assert driver.find_elements(*by_testid("account-menu-button")) == []
