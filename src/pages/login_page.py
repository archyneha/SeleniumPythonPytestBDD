from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/login"

    EMAIL_INPUT = (By.ID, "email")
    PASSWORD_INPUT = (By.ID, "password")
    SIGN_IN_BUTTON = (By.ID, "login-btn")
    # Server-side errors (e.g. wrong password) appear as a red toast.
    ERROR_TOAST = (By.XPATH, "//div[contains(@class,'bg-red-50')]//p")

    def is_loaded(self) -> bool:
        return (self.actions.is_visible(self.EMAIL_INPUT)
                and self.actions.is_visible(self.SIGN_IN_BUTTON))

    def enter_email(self, email: str):
        self.actions.type(self.EMAIL_INPUT, email)
        return self

    def enter_password(self, password: str):
        self.actions.type(self.PASSWORD_INPUT, password)
        return self

    def submit(self):
        self.actions.click(self.SIGN_IN_BUTTON)

    def login(self, email: str, password: str):
        self.enter_email(email).enter_password(password).submit()

    # ---------- errors ----------
    def field_error_shown(self, message: str) -> bool:
        """Client-side validation messages render as <p> under the field."""
        return self.actions.is_visible((By.XPATH, f"//form//p[normalize-space()=\"{message}\"]"))

    def error_toast_text(self) -> str:
        return self.actions.text_of(self.ERROR_TOAST)

    def is_still_on_login(self) -> bool:
        return self.actions.wait_for_url(self.url)
