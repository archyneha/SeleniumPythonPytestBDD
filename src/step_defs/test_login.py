from pytest_bdd import scenarios, then, when

from pages.home_page import HomePage
from utils.step_parsers import cucumber_parse

scenarios("login.feature")

WRONG_PASSWORD = "WrongPass#123"


@when("the user logs in with valid credentials")
def login_with_valid_credentials(login_page, credentials):
    login_page.login(credentials["username"], credentials["password"])


@when("the user logs in with a registered email and a wrong password")
def login_with_wrong_password(login_page, credentials):
    login_page.login(credentials["username"], WRONG_PASSWORD)


# cucumber_parse (a regex under the hood) so empty Examples values like "" still
# match, while the VS Code Cucumber extension can still resolve the step.
@when(cucumber_parse(
    "the user logs in with email {string} and password {string}", "email", "password"
))
def login_with(login_page, email, password):
    login_page.login(email, password)


@then("the user should land on the Home page", target_fixture="home_page")
def verify_home_page(driver):
    home = HomePage(driver)
    assert home.is_loaded(), (
        f"Expected Home page at {home.url}, but got {driver.current_url}"
    )
    return home


@then("the logged-in user's email should be displayed")
def verify_user_email(home_page, credentials):
    actual = home_page.logged_in_email()
    assert actual.lower() == credentials["username"].lower(), (
        f"Expected logged-in email {credentials['username']!r}, got {actual!r}"
    )


@then(cucumber_parse("the error {string} should be shown", "message"))
def verify_field_error(login_page, message):
    assert login_page.field_error_shown(message), f'Validation message "{message}" not shown'


@then("a login error message should be shown")
def verify_error_toast(login_page):
    text = login_page.error_toast_text()
    assert text, "Expected a login error toast, but it was empty"


@then("the user should stay on the login page")
def verify_still_on_login(login_page, driver):
    assert login_page.is_still_on_login(), f"Expected to stay on login, got {driver.current_url}"
    assert login_page.is_loaded(), "Login form is no longer displayed"
