from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class EventsPage(BasePage):
    path = "/events"

    # ---------- private locators ----------
    __HEADING = (By.XPATH, "//*[self::h1 or self::h2][normalize-space()='Upcoming Events']")
    __EVENT_CARDS = (By.CSS_SELECTOR, "[data-testid='event-card']")
    __CARD_TITLES = (By.CSS_SELECTOR, "[data-testid='event-card'] h3")
    __BOOK_NOW_BUTTONS = (By.CSS_SELECTOR, "[data-testid='book-now-btn']")
    __SEARCH_INPUT = (By.CSS_SELECTOR, "input[placeholder^='Search events']")
    __NO_EVENTS = (By.XPATH, "//*[normalize-space(text())='No events found']")

    # ---------- getters ----------
    def get_heading(self):
        return self.__HEADING

    def get_event_cards(self):
        return self.__EVENT_CARDS

    def get_card_titles(self):
        return self.__CARD_TITLES

    def get_book_now_buttons(self):
        return self.__BOOK_NOW_BUTTONS

    def get_search_input(self):
        return self.__SEARCH_INPUT

    def get_no_events(self):
        return self.__NO_EVENTS

    # ---------- page actions ----------
    def is_loaded(self) -> bool:
        return self.actions.wait_for_url(self.url) and self.actions.is_visible(self.get_heading())

    def event_cards(self):
        # The list shows skeleton placeholders while loading / re-rendering,
        # so wait until real cards exist instead of grabbing them once.
        return self.actions.wait_for_elements(self.get_event_cards(), "No event cards rendered")

    def event_titles(self) -> list[str]:
        return self.actions.wait_for_texts(self.get_card_titles(), "No event titles rendered")

    def first_card_has_book_now_button(self) -> bool:
        card = self.event_cards()[0]
        return bool(self.actions.find_child_elements(card, self.get_book_now_buttons()))

    def search(self, text: str):
        self.actions.type(self.get_search_input(), text)
        # Search is debounced and pushes ?search=... into the URL; wait for that.
        self.actions.wait_for_url_contains("search=", f"Search for {text!r} was not applied")
        return self

    def wait_for_results_matching(self, text: str) -> bool:
        """True once every visible card title contains `text` (case-insensitive)."""
        def all_match():
            titles = self.actions.texts_of(self.get_card_titles())
            return bool(titles) and all(text.lower() in t.lower() for t in titles)
        return bool(self.actions.wait_until_or_false(all_match))

    def no_events_message_shown(self) -> bool:
        return self.actions.is_visible(self.get_no_events())

    def open_first_event(self) -> str:
        title = self.event_titles()[0]
        self.actions.click(self.get_card_titles())
        return title

    def is_on_event_details(self) -> bool:
        return self.actions.wait_for_url_matching(r"/events/[^/?#]+$")
