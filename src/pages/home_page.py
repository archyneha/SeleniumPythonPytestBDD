from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class HomePage(BasePage):
    path = "/"

    # ---------- private locators ----------
    __NAV_HOME = (By.CSS_SELECTOR, "[data-testid='nav-home']")
    __USER_EMAIL = (By.CSS_SELECTOR, "[data-testid='user-email-display']")
    __LOGOUT_BUTTON = (By.CSS_SELECTOR, "[data-testid='logout-btn']")
    __HERO_HEADING = (By.TAG_NAME, "h1")

    # ---------- getters ----------
    def get_nav_home(self):
        return self.__NAV_HOME

    def get_user_email(self):
        return self.__USER_EMAIL

    def get_logout_button(self):
        return self.__LOGOUT_BUTTON

    def get_hero_heading(self):
        return self.__HERO_HEADING

    # ---------- page actions ----------
    def is_loaded(self) -> bool:
        return (self.actions.wait_for_url(self.url)
                and self.actions.is_visible(self.get_nav_home())
                and self.actions.is_visible(self.get_logout_button()))

    def logged_in_email(self) -> str:
        return self.actions.text_of(self.get_user_email())
