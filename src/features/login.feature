@login
Feature: EventHub login
  As a registered EventHub user
  I want to sign in
  So that I land on the Home page by default

  Background:
    Given the user is on the EventHub login page

  @smoke @sanity
  Scenario: Login page shows the EventHub title
    Then the page title should contain "EventHub"

  @smoke @sanity
  Scenario: Default page after login is Home with EventHub title
    When the user logs in with valid credentials
    Then the user should land on the Home page
    And the page title should contain "EventHub"
    And the logged-in user's email should be displayed

  @negative
  Scenario Outline: Login form validation rejects invalid input
    When the user logs in with the "<case>" invalid input
    Then the validation error for that input should be shown
    And the user should stay on the login page

    # Each case's email, password and expected message are in src/data/test_data.json
    Examples:
      | case                 |
      | invalid_email_format |
      | empty_email          |
      | short_password       |
      | empty_password       |

  @negative @sanity
  Scenario: Login fails with a wrong password
    When the user logs in with a registered email and a wrong password
    Then a login error message should be shown
    And the user should stay on the login page
