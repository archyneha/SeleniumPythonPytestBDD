"""Creates WebDriver instances. Selenium Manager resolves drivers automatically."""
from selenium import webdriver

from config import settings

WINDOW_SIZE = "1920,1080"


def create_driver(browser: str = settings.BROWSER, headless: bool = settings.HEADLESS):
    browser = browser.lower()
    if browser == "chrome":
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument(f"--window-size={WINDOW_SIZE}")
        options.add_argument("--disable-notifications")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_experimental_option("prefs", {"credentials_enable_service": False,
                                                  "profile.password_manager_enabled": False})
        driver = webdriver.Chrome(options=options)
    elif browser == "firefox":
        options = webdriver.FirefoxOptions()
        if headless:
            options.add_argument("-headless")
        driver = webdriver.Firefox(options=options)
        driver.set_window_size(*map(int, WINDOW_SIZE.split(",")))
    elif browser == "edge":
        options = webdriver.EdgeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument(f"--window-size={WINDOW_SIZE}")
        driver = webdriver.Edge(options=options)
    else:
        raise ValueError(f"Unsupported browser: {browser!r} (use chrome, firefox or edge)")

    # Explicit waits only: mixing implicit and explicit waits causes unpredictable timeouts.
    driver.implicitly_wait(0)
    driver.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)
    return driver
