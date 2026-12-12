from pytest_bdd import scenarios, then, when

from pages.home_page import HomePage
from utils.step_parsers import cucumber_parse

scenarios("login.feature")


@when("the user logs in with valid credentials")
def login_with_valid_credentials(login_page, credentials):
    login_page.login(credentials["username"], credentials["password"])


@when("the user logs in with a registered email and a wrong password")
def login_with_wrong_password(login_page, credentials, test_data):
    login_page.login(credentials["username"], test_data["login"]["wrong_password"])


# The Examples table names a case; its email, password and expected message live in
# test_data.json under login.invalid_inputs. cucumber_parse keeps the step resolvable
# by the VS Code Cucumber extension.
@when(cucumber_parse("the user logs in with the {string} invalid input", "case"),
      target_fixture="invalid_input")
def login_with_invalid_input(login_page, test_data, case):
    cases = test_data["login"]["invalid_inputs"]
    assert case in cases, f"No login.invalid_inputs.{case} in test_data.json (have: {', '.join(cases)})"
    data = cases[case]
    login_page.login(data["email"], data["password"])
    return data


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


@then("the validation error for that input should be shown")
def verify_field_error(login_page, invalid_input):
    message = invalid_input["message"]
    assert login_page.field_error_shown(message), f'Validation message "{message}" not shown'


@then("a login error message should be shown")
def verify_error_toast(login_page):
    text = login_page.error_toast_text()
    assert text, "Expected a login error toast, but it was empty"


@then("the user should stay on the login page")
def verify_still_on_login(login_page, driver):
    assert login_page.is_still_on_login(), f"Expected to stay on login, got {driver.current_url}"
    assert login_page.is_loaded(), "Login form is no longer displayed"
