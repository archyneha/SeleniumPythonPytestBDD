@events
Feature: Browse events
  As a logged-in EventHub user
  I want to browse and search upcoming events
  So that I can find an event to book

  Background:
    Given the user is logged in
    When the user opens the Events tab

  @smoke @sanity
  Scenario: Events tab lists upcoming events
    Then the Events page should be displayed
    And at least one event card should be listed
    And each event card should show a "Book Now" button

  @sanity
  Scenario: Search finds an existing event
    When the user searches for the first listed event
    Then only events matching that title should be listed

  @negative
  Scenario: Search for an unknown event shows an empty state
    When the user searches for an event that does not exist
    Then the "No events found" message should be shown

  @sanity
  Scenario: Opening an event shows its details page
    When the user opens the first event
    Then the event details page should be displayed
