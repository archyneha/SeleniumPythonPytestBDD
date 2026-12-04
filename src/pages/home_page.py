from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class HomePage(BasePage):
    path = "/"

    NAV_HOME = (By.CSS_SELECTOR, "[data-testid='nav-home']")
    USER_EMAIL = (By.CSS_SELECTOR, "[data-testid='user-email-display']")
    LOGOUT_BUTTON = (By.CSS_SELECTOR, "[data-testid='logout-btn']")
    HERO_HEADING = (By.TAG_NAME, "h1")

    def is_loaded(self) -> bool:
        return (self.actions.wait_for_url(self.url)
                and self.actions.is_visible(self.NAV_HOME)
                and self.actions.is_visible(self.LOGOUT_BUTTON))

    def logged_in_email(self) -> str:
        return self.actions.text_of(self.USER_EMAIL)
