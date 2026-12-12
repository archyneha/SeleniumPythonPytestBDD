from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class BookingsPage(BasePage):
    path = "/bookings"

    # ---------- private locators ----------
    __HEADING = (By.XPATH, "//*[self::h1 or self::h2][normalize-space()='My Bookings']")
    __BOOKING_CARDS = (By.CSS_SELECTOR, "[data-testid='booking-card']")
    __BOOKING_ID = (By.CSS_SELECTOR, "[data-testid='booking-id']")
    __NO_BOOKINGS = (By.XPATH, "//*[normalize-space(text())='No bookings yet']")
    __BROWSE_EVENTS = (By.XPATH, "//*[self::a or self::button][normalize-space()='Browse Events']")

    # ---------- getters ----------
    def get_heading(self):
        return self.__HEADING

    def get_booking_cards(self):
        return self.__BOOKING_CARDS

    def get_booking_id(self):
        return self.__BOOKING_ID

    def get_no_bookings(self):
        return self.__NO_BOOKINGS

    def get_browse_events(self):
        return self.__BROWSE_EVENTS

    # ---------- page actions ----------
    def is_loaded(self) -> bool:
        return self.actions.wait_for_url(self.url) and self.actions.is_visible(self.get_heading())

    def wait_for_content(self) -> str | None:
        """Wait until either booking cards or the empty state render.
        Returns 'bookings', 'empty', or None on timeout."""
        def state():
            if self.actions.is_present(self.get_booking_cards()):
                return "bookings"
            if self.actions.is_present(self.get_no_bookings()):
                return "empty"
            return False
        return self.actions.wait_until_or_false(state) or None

    def booking_cards(self):
        return self.actions.find_elements(self.get_booking_cards())

    def every_card_has_booking_id(self) -> bool:
        return all(self.actions.child_text(card, self.get_booking_id())
                   for card in self.booking_cards())
