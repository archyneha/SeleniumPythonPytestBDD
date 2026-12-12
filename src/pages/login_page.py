from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/login"

    # ---------- private locators ----------
    __EMAIL_INPUT = (By.ID, "email")
    __PASSWORD_INPUT = (By.ID, "password")
    __SIGN_IN_BUTTON = (By.ID, "login-btn")
    # Server-side errors (e.g. wrong password) appear as a red toast.
    __ERROR_TOAST = (By.XPATH, "//div[contains(@class,'bg-red-50')]//p")
    # Client-side validation messages render as <p> under the field.
    __FIELD_ERROR_XPATH = "//form//p[normalize-space()=\"{message}\"]"

    # ---------- getters ----------
    def get_email_input(self):
        return self.__EMAIL_INPUT

    def get_password_input(self):
        return self.__PASSWORD_INPUT

    def get_sign_in_button(self):
        return self.__SIGN_IN_BUTTON

    def get_error_toast(self):
        return self.__ERROR_TOAST

    def get_field_error(self, message: str):
        return By.XPATH, self.__FIELD_ERROR_XPATH.format(message=message)

    # ---------- page actions ----------
    def is_loaded(self) -> bool:
        return (self.actions.is_visible(self.get_email_input())
                and self.actions.is_visible(self.get_sign_in_button()))

    def enter_email(self, email: str):
        self.actions.type(self.get_email_input(), email)
        return self

    def enter_password(self, password: str):
        self.actions.type(self.get_password_input(), password)
        return self

    def submit(self):
        self.actions.click(self.get_sign_in_button())

    def login(self, email: str, password: str):
        self.enter_email(email).enter_password(password).submit()

    # ---------- errors ----------
    def field_error_shown(self, message: str) -> bool:
        return self.actions.is_visible(self.get_field_error(message))

    def error_toast_text(self) -> str:
        return self.actions.text_of(self.get_error_toast())

    def is_still_on_login(self) -> bool:
        return self.actions.wait_for_url(self.url)
