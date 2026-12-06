"""Steps shared by all features (pytest-bdd picks up steps defined in conftest.py)."""
from pytest_bdd import given, parsers, then

from pages.home_page import HomePage
from pages.login_page import LoginPage


@given("the user is on the EventHub login page", target_fixture="login_page")
def open_login_page(driver):
    page = LoginPage(driver).open()
    assert page.is_loaded(), f"Login page did not load. URL: {driver.current_url}"
    return page


@given("the user is logged in", target_fixture="home_page")
def logged_in_user(driver, credentials):
    LoginPage(driver).open().login(credentials["username"], credentials["password"])
    home = HomePage(driver)
    assert home.is_loaded(), f"Login failed; current URL: {driver.current_url}"
    return home


# "{string}" is both a pytest-bdd parse field and a built-in Cucumber Expression
# type, so the VS Code Cucumber extension can match this step too. The field
# captures the quotes, which the converter strips.
@then(
    parsers.parse("the page title should contain {string}"),
    converters={"string": lambda s: s.strip('"')},
)
def verify_title(driver, string):
    expected = string
    page = LoginPage(driver)  # any page object works for title checks
    assert page.wait_for_title_contains(expected), (
        f'Expected title to contain "{expected}", actual title: "{driver.title}"'
    )
