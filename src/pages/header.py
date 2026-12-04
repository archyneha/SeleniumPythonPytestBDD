from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class Header(BasePage):
    """Top navigation bar shown on every page after login."""

    NAV_HOME = (By.CSS_SELECTOR, "[data-testid='nav-home']")
    NAV_EVENTS = (By.CSS_SELECTOR, "[data-testid='nav-events']")
    NAV_BOOKINGS = (By.CSS_SELECTOR, "[data-testid='nav-bookings']")
    USER_EMAIL = (By.CSS_SELECTOR, "[data-testid='user-email-display']")
    LOGOUT_BUTTON = (By.CSS_SELECTOR, "[data-testid='logout-btn']")

    def go_to_home(self):
        self.actions.click(self.NAV_HOME)

    def go_to_events(self):
        self.actions.click(self.NAV_EVENTS)

    def go_to_bookings(self):
        self.actions.click(self.NAV_BOOKINGS)

    def logout(self):
        self.actions.click(self.LOGOUT_BUTTON)
