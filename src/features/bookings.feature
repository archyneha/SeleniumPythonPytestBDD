@bookings
Feature: My Bookings
  As a logged-in EventHub user
  I want to see my bookings
  So that I can review the tickets I have booked

  Background:
    Given the user is logged in
    When the user opens the My Bookings tab

  @smoke @sanity
  Scenario: My Bookings tab opens the bookings page
    Then the My Bookings page should be displayed
    And the page title should contain "EventHub"

  @sanity
  Scenario: My Bookings shows bookings or an empty state
    Then the My Bookings page should be displayed
    And either booking cards or the empty-state message should be shown

  Scenario: Each booking shows a booking id
    Then the My Bookings page should be displayed
    And every booking card should show a booking id
