"""Creates WebDriver instances. Selenium Manager resolves drivers automatically."""
from selenium import webdriver  # Selenium's browser classes (Chrome/Firefox/Edge) and their Options

from config import settings  # Project config: BROWSER, HEADLESS, PAGE_LOAD_TIMEOUT

WINDOW_SIZE = "1920,1080"  # Fixed window size so page layout is the same on every run

# create_driver() is the framework's "browser maker". Tests ask it for a browser by name, and it does all the setup work and hands back a ready browser. That keeps the setup code in one place, so it's easy to change and easy to switch browsers.
def create_driver(browser: str = settings.BROWSER, headless: bool = settings.HEADLESS):  # Defaults come from settings
    browser = browser.lower()  # Accept "Chrome", "CHROME", "chrome" alike
    if browser == "chrome":
        options = webdriver.ChromeOptions()  # Holds Chrome flags/prefs (replaces DesiredCapabilities)
        if headless:
            options.add_argument("--headless=new")  # Run without a visible window (new headless mode)
        options.add_argument(f"--window-size={WINDOW_SIZE}")  # Open at 1920x1080
        options.add_argument("--disable-notifications")  # Block "Allow notifications?" pop-ups
        options.add_argument("--no-sandbox")  # Needed on Linux CI runners (e.g. GitHub Actions)
        options.add_argument("--disable-dev-shm-usage")  # Use /tmp instead of small /dev/shm (avoids crashes on Linux CI)
        options.add_experimental_option("prefs", {"credentials_enable_service": False,  # Turn off password saving
                                                  "profile.password_manager_enabled": False})  # No "Save password?" prompt
        driver = webdriver.Chrome(options=options)  # Launch Chrome; no driver path, so Selenium Manager finds chromedriver
    elif browser == "firefox":
        options = webdriver.FirefoxOptions()  # Holds Firefox flags/prefs
        if headless:
            options.add_argument("-headless")  # Firefox headless flag (single dash)
        driver = webdriver.Firefox(options=options)  # Launch Firefox; Selenium Manager finds geckodriver
        driver.set_window_size(*map(int, WINDOW_SIZE.split(",")))  # Resize after launch: "1920,1080" -> (1920, 1080)
    elif browser == "edge":
        options = webdriver.EdgeOptions()  # Holds Edge flags (Chromium-based, same flags as Chrome)
        if headless:
            options.add_argument("--headless=new")  # Run without a visible window
        options.add_argument(f"--window-size={WINDOW_SIZE}")  # Open at 1920x1080
        driver = webdriver.Edge(options=options)  # Launch Edge; Selenium Manager finds msedgedriver
    else:
        raise ValueError(f"Unsupported browser: {browser!r} (use chrome, firefox or edge)")  # Fail fast on unknown names

    # Explicit waits only: mixing implicit and explicit waits causes unpredictable timeouts.
    driver.implicitly_wait(0)  # Turn off implicit waits
    driver.set_page_load_timeout(settings.PAGE_LOAD_TIMEOUT)  # Max seconds driver.get() waits for a page to load
    return driver  # Hand the ready browser to the caller (e.g. a fixture in conftest.py)
