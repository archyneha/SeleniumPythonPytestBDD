from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class Header(BasePage):
    """Top navigation bar shown on every page after login."""

    # ---------- private locators ----------
    __NAV_HOME = (By.CSS_SELECTOR, "[data-testid='nav-home']")
    __NAV_EVENTS = (By.CSS_SELECTOR, "[data-testid='nav-events']")
    __NAV_BOOKINGS = (By.CSS_SELECTOR, "[data-testid='nav-bookingss']")
    __USER_EMAIL = (By.CSS_SELECTOR, "[data-testid='user-email-display']")
    __LOGOUT_BUTTON = (By.CSS_SELECTOR, "[data-testid='logout-btn']")

    # ---------- getters ----------
    def get_nav_home(self):
        return self.__NAV_HOME

    def get_nav_events(self):
        return self.__NAV_EVENTS

    def get_nav_bookings(self):
        return self.__NAV_BOOKINGS

    def get_user_email(self):
        return self.__USER_EMAIL

    def get_logout_button(self):
        return self.__LOGOUT_BUTTON

    # ---------- page actions ----------
    def go_to_home(self):
        self.actions.click(self.get_nav_home())

    def go_to_events(self):
        self.actions.click(self.get_nav_events())

    def go_to_bookings(self):
        self.actions.click(self.get_nav_bookings())

    def logout(self):
        self.actions.click(self.get_logout_button())
