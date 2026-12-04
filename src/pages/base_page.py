"""Base page: holds the driver and an Actions helper. All element access and
waits go through self.actions (see utils/actions.py)."""
from selenium.webdriver.remote.webdriver import WebDriver

from config import settings
from utils.actions import Actions


class BasePage:
    path = "/"

    def __init__(self, driver: WebDriver, timeout: int = settings.EXPLICIT_WAIT):
        self.driver = driver
        self.actions = Actions(driver, timeout)

    @property
    def url(self) -> str:
        return f"{settings.BASE_URL}{self.path}"

    def open(self):
        self.actions.open_url(self.url)
        return self

    @property
    def title(self) -> str:
        return self.actions.title

    def wait_for_title_contains(self, text: str) -> bool:
        return self.actions.wait_for_title_contains(text)
