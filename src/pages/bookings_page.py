from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class BookingsPage(BasePage):
    path = "/bookings"

    HEADING = (By.XPATH, "//*[self::h1 or self::h2][normalize-space()='My Bookings']")
    BOOKING_CARDS = (By.CSS_SELECTOR, "[data-testid='booking-card']")
    BOOKING_ID = (By.CSS_SELECTOR, "[data-testid='booking-id']")
    NO_BOOKINGS = (By.XPATH, "//*[normalize-space(text())='No bookings yet']")
    BROWSE_EVENTS = (By.XPATH, "//*[self::a or self::button][normalize-space()='Browse Events']")

    def is_loaded(self) -> bool:
        return self.actions.wait_for_url(self.url) and self.actions.is_visible(self.HEADING)

    def wait_for_content(self) -> str | None:
        """Wait until either booking cards or the empty state render.
        Returns 'bookings', 'empty', or None on timeout."""
        def state():
            if self.actions.is_present(self.BOOKING_CARDS):
                return "bookings"
            if self.actions.is_present(self.NO_BOOKINGS):
                return "empty"
            return False
        return self.actions.wait_until_or_false(state) or None

    def booking_cards(self):
        return self.actions.find_elements(self.BOOKING_CARDS)

    def every_card_has_booking_id(self) -> bool:
        return all(self.actions.child_text(card, self.BOOKING_ID)
                   for card in self.booking_cards())
