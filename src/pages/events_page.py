from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class EventsPage(BasePage):
    path = "/events"

    HEADING = (By.XPATH, "//*[self::h1 or self::h2][normalize-space()='Upcoming Events']")
    EVENT_CARDS = (By.CSS_SELECTOR, "[data-testid='event-card']")
    CARD_TITLES = (By.CSS_SELECTOR, "[data-testid='event-card'] h3")
    BOOK_NOW_BUTTONS = (By.CSS_SELECTOR, "[data-testid='book-now-btn']")
    SEARCH_INPUT = (By.CSS_SELECTOR, "input[placeholder^='Search events']")
    NO_EVENTS = (By.XPATH, "//*[normalize-space(text())='No events found']")

    def is_loaded(self) -> bool:
        return self.actions.wait_for_url(self.url) and self.actions.is_visible(self.HEADING)

    def event_cards(self):
        # The list shows skeleton placeholders while loading / re-rendering,
        # so wait until real cards exist instead of grabbing them once.
        return self.actions.wait_for_elements(self.EVENT_CARDS, "No event cards rendered")

    def event_titles(self) -> list[str]:
        return self.actions.wait_for_texts(self.CARD_TITLES, "No event titles rendered")

    def first_card_has_book_now_button(self) -> bool:
        card = self.event_cards()[0]
        return bool(self.actions.find_child_elements(card, self.BOOK_NOW_BUTTONS))

    def search(self, text: str):
        self.actions.type(self.SEARCH_INPUT, text)
        # Search is debounced and pushes ?search=... into the URL; wait for that.
        self.actions.wait_for_url_contains("search=", f"Search for {text!r} was not applied")
        return self

    def wait_for_results_matching(self, text: str) -> bool:
        """True once every visible card title contains `text` (case-insensitive)."""
        def all_match():
            titles = self.actions.texts_of(self.CARD_TITLES)
            return bool(titles) and all(text.lower() in t.lower() for t in titles)
        return bool(self.actions.wait_until_or_false(all_match))

    def no_events_message_shown(self) -> bool:
        return self.actions.is_visible(self.NO_EVENTS)

    def open_first_event(self) -> str:
        title = self.event_titles()[0]
        self.actions.click(self.CARD_TITLES)
        return title

    def is_on_event_details(self) -> bool:
        return self.actions.wait_for_url_matching(r"/events/[^/?#]+$")
