import pytest
from pytest_bdd import scenarios, then, when

from pages.bookings_page import BookingsPage
from pages.header import Header

scenarios("bookings.feature")


@when("the user opens the My Bookings tab", target_fixture="bookings_page")
def open_bookings_tab(driver):
    Header(driver).go_to_bookings()
    return BookingsPage(driver)


@then("the My Bookings page should be displayed")
def verify_bookings_page(bookings_page, driver):
    assert bookings_page.is_loaded(), f"My Bookings page not loaded; URL: {driver.current_url}"


@then("either booking cards or the empty-state message should be shown")
def verify_bookings_content(bookings_page):
    assert bookings_page.wait_for_content() in {"bookings", "empty"}, (
        "Neither booking cards nor 'No bookings yet' were shown"
    )


@then("every booking card should show a booking id")
def verify_booking_ids(bookings_page):
    if bookings_page.wait_for_content() == "empty":
        pytest.skip("Account has no bookings; nothing to check")
    assert bookings_page.every_card_has_booking_id(), "A booking card is missing its booking id"
