from pytest_bdd import scenarios, then, when

from pages.events_page import EventsPage
from pages.header import Header

scenarios("events.feature")

NONSENSE_SEARCH = "zzqx-no-such-event-123"


@when("the user opens the Events tab", target_fixture="events_page")
def open_events_tab(driver):
    Header(driver).go_to_events()
    return EventsPage(driver)


@then("the Events page should be displayed")
def verify_events_page(events_page, driver):
    assert events_page.is_loaded(), f"Events page not loaded; URL: {driver.current_url}"


@then("at least one event card should be listed")
def verify_event_cards(events_page):
    assert len(events_page.event_cards()) > 0, "No event cards found"


@then('each event card should show a "Book Now" button')
def verify_book_now(events_page):
    assert events_page.first_card_has_book_now_button(), "Event card has no Book Now button"


@when("the user searches for the first listed event", target_fixture="searched_title")
def search_first_event(events_page):
    title = events_page.event_titles()[0]
    events_page.search(title)
    return title


@then("only events matching that title should be listed")
def verify_search_results(events_page, searched_title):
    assert events_page.wait_for_results_matching(searched_title), (
        f"Results do not all match {searched_title!r}: {events_page.event_titles()}"
    )


@when("the user searches for an event that does not exist")
def search_nonexistent(events_page):
    events_page.search(NONSENSE_SEARCH)


@then('the "No events found" message should be shown')
def verify_no_events(events_page):
    assert events_page.no_events_message_shown(), '"No events found" message not shown'


@when("the user opens the first event", target_fixture="opened_title")
def open_first_event(events_page):
    return events_page.open_first_event()


@then("the event details page should be displayed")
def verify_event_details(events_page, driver):
    assert events_page.is_on_event_details(), f"Not on an event details page: {driver.current_url}"
