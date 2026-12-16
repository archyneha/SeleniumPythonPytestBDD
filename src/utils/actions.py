"""
actions.py - one reusable wrapper around Selenium WebDriver.

Page objects call `self.actions.click(...)`, `self.actions.type(...)` etc.
instead of touching the driver directly. Benefits:
  * Every wait, retry and log line lives in ONE place (DRY).
  * Page objects stay short: they only describe WHAT to do, not HOW.
  * If Selenium changes, only this file needs updating.

A "locator" everywhere below is a tuple, e.g. (By.ID, "email").

Sections in this file:
   1. Waits                 7. Dropdowns (<select>)
   2. Navigation            8. Checkboxes
   3. Finding elements      9. Scrolling and JavaScript
   4. Click and type       10. Frames and windows
   5. Reading text         11. Alerts
   6. Mouse actions        12. Screenshots
"""
import re

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

from config import settings
from utils.log_manager import LogManager

MAX_ATTEMPTS = 3        # retries for click/type when the element is re-rendered
POLL_FREQUENCY = 0.25   # how often (seconds) an explicit wait re-checks its condition


class Actions:

    def __init__(self, driver, timeout=settings.EXPLICIT_WAIT):
        self.driver = driver
        self.timeout = timeout
        self.log = LogManager.get_logger("actions")

        # Interview: this is an EXPLICIT wait. It polls a condition every
        # POLL_FREQUENCY seconds until it is true or `timeout` runs out.
        # Ignoring StaleElementReferenceException means "keep polling" if the
        # element is replaced in the DOM while we wait.
        self.wait = WebDriverWait(
            driver,
            timeout,
            poll_frequency=POLL_FREQUENCY,
            ignored_exceptions=[StaleElementReferenceException],
        )

    # =====================================================================
    # 1. WAITS
    # Interview: prefer explicit waits over time.sleep() (slow and flaky) and
    # over implicit waits (global, and mixing both gives unpredictable timeouts).
    # =====================================================================

    def wait_until(self, condition, message=""):
        """Wait until condition() returns something truthy, then return it.
        Raises TimeoutException if it never does."""
        return self.wait.until(lambda _driver: condition(), message=message)

    def wait_until_or_false(self, condition):
        """Same as wait_until, but returns False on timeout instead of raising.
        Handy for checks like 'is the page loaded?'."""
        try:
            return self.wait_until(condition)
        except TimeoutException:
            return False

    def wait_for_visible(self, locator):
        """Element is in the DOM AND displayed (has size, not hidden)."""
        return self.wait.until(
            EC.visibility_of_element_located(locator),
            message=f"Element not visible: {locator}",
        )

    def wait_for_clickable(self, locator):
        """Element is visible AND enabled."""
        return self.wait.until(
            EC.element_to_be_clickable(locator),
            message=f"Element not clickable: {locator}",
        )

    def wait_for_present(self, locator):
        """Element is in the DOM (it may still be hidden)."""
        return self.wait.until(
            EC.presence_of_element_located(locator),
            message=f"Element not present: {locator}",
        )

    def wait_for_invisible(self, locator):
        """Element is hidden or removed, e.g. a loading spinner going away."""
        return self.wait.until(
            EC.invisibility_of_element_located(locator),
            message=f"Element still visible: {locator}",
        )

    def wait_for_elements(self, locator, message=""):
        """Wait until at least one element matches, then return all matches."""
        return self.wait_until(
            lambda: self.find_elements(locator),
            message or f"No elements found: {locator}",
        )

    def wait_for_text_in_element(self, locator, text):
        return self.wait.until(
            EC.text_to_be_present_in_element(locator, text),
            message=f"Text {text!r} not found in {locator}",
        )

    def wait_for_page_ready(self):
        """Wait until the browser reports document.readyState == 'complete'."""
        self.wait_until(
            lambda: self.execute_js("return document.readyState") == "complete",
            "Page did not finish loading",
        )

    # =====================================================================
    # 2. NAVIGATION
    # =====================================================================

    def open_url(self, url):
        self.driver.get(url)
        self.wait_for_page_ready()

    def refresh(self):
        self.driver.refresh()
        self.wait_for_page_ready()

    def go_back(self):
        self.driver.back()

    def go_forward(self):
        self.driver.forward()

    @property
    def current_url(self):
        return self.driver.current_url

    @property
    def title(self):
        return self.driver.title

    def wait_for_url(self, url):
        """True if the URL becomes exactly `url` (a trailing '/' is ignored)."""
        def url_matches():
            return self.current_url.rstrip("/") == url.rstrip("/")
        return bool(self.wait_until_or_false(url_matches))

    def wait_for_url_contains(self, text, message=""):
        """Raises if the URL never contains `text`."""
        self.wait_until(
            lambda: text in self.current_url,
            message or f"URL never contained {text!r}",
        )

    def wait_for_url_matching(self, pattern):
        """True if the URL matches the regex `pattern`, e.g. r'/events/\\d+$'."""
        def url_matches():
            return re.search(pattern, self.current_url.rstrip("/"))
        return bool(self.wait_until_or_false(url_matches))

    def wait_for_title_contains(self, text):
        """True if the page title contains `text` (case-insensitive)."""
        def title_matches():
            return text.lower() in self.title.lower()
        return bool(self.wait_until_or_false(title_matches))

    # =====================================================================
    # 3. FINDING ELEMENTS
    # Interview: find_element raises NoSuchElementException if nothing matches;
    # find_elements returns an empty list instead, so it is safe for checks.
    # =====================================================================

    def find(self, locator):
        """Return ONE visible element. Waits for it."""
        return self.wait_for_visible(locator)

    def find_elements(self, locator):
        """Return ALL matching elements right now. No wait; may be []."""
        return self.driver.find_elements(*locator)

    def find_child_elements(self, parent, locator):
        """Search only inside `parent`, e.g. the buttons inside one card."""
        return parent.find_elements(*locator)

    def is_present(self, locator):
        """True if the element is in the DOM right now. No wait."""
        return len(self.find_elements(locator)) > 0

    def is_visible(self, locator, timeout=None):
        """True if the element becomes visible within `timeout` seconds."""
        try:
            WebDriverWait(self.driver, timeout or self.timeout).until(
                EC.visibility_of_element_located(locator)
            )
            return True
        except TimeoutException:
            return False

    def is_enabled(self, locator):
        return self.find(locator).is_enabled()

    def is_selected(self, locator):
        """For checkboxes and radio buttons."""
        return self.find(locator).is_selected()

    def count(self, locator):
        return len(self.find_elements(locator))

    # =====================================================================
    # 4. CLICK AND TYPE
    # Interview: two common exceptions handled here:
    #  * StaleElementReferenceException - the page re-rendered, so our element
    #    reference is old. Fix: find the element again and retry.
    #  * ElementClickInterceptedException - another element (overlay, sticky
    #    header, toast) is on top. Fix: click through JavaScript instead.
    # =====================================================================

    def click(self, locator):
        """Wait until clickable, scroll it into view, click.
        Retries if the element goes stale; uses a JS click if it is covered."""
        self.log.info("Click: %s", locator)

        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                element = self.wait_for_clickable(locator)
                self.scroll_to(element)
                element.click()
                return

            except StaleElementReferenceException:
                self.log.warning("Stale element on %s (attempt %d/%d), retrying",
                                 locator, attempt, MAX_ATTEMPTS)

            except ElementClickInterceptedException:
                self.log.warning("Click intercepted on %s, using JS click", locator)
                self.js_click(self.find(locator))
                return

            except TimeoutException:
                self.log.error("Element never became clickable: %s", locator)
                raise

        self.log.error("Could not click %s after %d attempts", locator, MAX_ATTEMPTS)
        raise AssertionError(f"Could not click {locator}")

    def type(self, locator, text):
        """Clear the field, type `text`, and check the field really holds it.
        Retries if the element goes stale or the value did not stick."""
        for _attempt in range(MAX_ATTEMPTS):
            try:
                element = self.find(locator)
                element.clear()
                element.send_keys(text)
                if element.get_attribute("value") == text:
                    return
            except StaleElementReferenceException:
                pass  # page re-rendered: find the element again and retry

        raise AssertionError(f"Could not type into {locator}")

    def clear(self, locator):
        self.find(locator).clear()

    def press_key(self, locator, key):
        """Send a special key, e.g. press_key(SEARCH_INPUT, Keys.ENTER)."""
        self.find(locator).send_keys(key)

    def press_enter(self, locator):
        self.press_key(locator, Keys.ENTER)

    def submit(self, locator):
        """Submit the <form> that contains this element."""
        self.find(locator).submit()

    # =====================================================================
    # 5. READING TEXT AND ATTRIBUTES
    # Interview: .text gives only VISIBLE text. For an <input>, what the user
    # typed is in the "value" attribute, not in .text.
    # =====================================================================

    def text_of(self, locator):
        return self.find(locator).text.strip()

    def texts_of(self, locator):
        """Text of every matching element right now. Blank ones are skipped."""
        texts = []
        for element in self.find_elements(locator):
            text = element.text.strip()
            if text:
                texts.append(text)
        return texts

    def wait_for_texts(self, locator, message=""):
        """Wait until matching elements have some text, then return those texts."""
        return self.wait_until(
            lambda: self.texts_of(locator),
            message or f"No text found for: {locator}",
        )

    def child_text(self, parent, locator):
        """Text of the first matching child of `parent`, or '' if none."""
        children = self.find_child_elements(parent, locator)
        if not children:
            return ""
        return children[0].text.strip()

    def attribute_of(self, locator, name):
        return self.find(locator).get_attribute(name)

    def value_of(self, locator):
        """What is currently typed in an input field."""
        return self.attribute_of(locator, "value")

    # =====================================================================
    # 6. MOUSE ACTIONS
    # Interview: ActionChains queues low-level mouse/keyboard steps and runs
    # them all when you call .perform().
    # =====================================================================

    def hover(self, locator):
        element = self.find(locator)
        ActionChains(self.driver).move_to_element(element).perform()

    def double_click(self, locator):
        self.log.info("Double-click: %s", locator)
        element = self.find(locator)
        ActionChains(self.driver).double_click(element).perform()

    def right_click(self, locator):
        self.log.info("Right-click: %s", locator)
        element = self.find(locator)
        ActionChains(self.driver).context_click(element).perform()

    def drag_and_drop(self, source, target):
        source_element = self.find(source)
        target_element = self.find(target)
        ActionChains(self.driver).drag_and_drop(source_element, target_element).perform()

    # =====================================================================
    # 7. DROPDOWNS
    # Interview: the Select class works ONLY with a real <select> tag.
    # Custom dropdowns built from <div>s are handled with normal clicks.
    # =====================================================================

    def select_by_text(self, locator, text):
        Select(self.find(locator)).select_by_visible_text(text)

    def select_by_value(self, locator, value):
        Select(self.find(locator)).select_by_value(value)

    def select_by_index(self, locator, index):
        Select(self.find(locator)).select_by_index(index)

    def selected_option_text(self, locator):
        return Select(self.find(locator)).first_selected_option.text.strip()

    # =====================================================================
    # 8. CHECKBOXES
    # Both methods are idempotent: they only click if the state must change.
    # =====================================================================

    def check(self, locator):
        if not self.is_selected(locator):
            self.click(locator)

    def uncheck(self, locator):
        if self.is_selected(locator):
            self.click(locator)

    # =====================================================================
    # 9. SCROLLING AND JAVASCRIPT
    # Interview: execute_script runs JS in the page; `arguments[0]` is the
    # first extra argument passed in (here, a WebElement).
    # =====================================================================

    def execute_js(self, script, *args):
        return self.driver.execute_script(script, *args)

    def scroll_to(self, element):
        """Scroll so the element is in the middle of the screen."""
        self.execute_js("arguments[0].scrollIntoView({block: 'center'});", element)

    def scroll_to_element(self, locator):
        self.scroll_to(self.find(locator))

    def scroll_to_top(self):
        self.execute_js("window.scrollTo(0, 0);")

    def scroll_to_bottom(self):
        self.execute_js("window.scrollTo(0, document.body.scrollHeight);")

    def js_click(self, element):
        """Click through JavaScript. Works even if another element covers it,
        but skips real-user checks, so use it only as a fallback."""
        self.log.info("JS click: <%s> %r", element.tag_name, element.text.strip()[:50])
        self.execute_js("arguments[0].click();", element)

    # =====================================================================
    # 10. FRAMES AND WINDOWS
    # Interview: Selenium can only see one frame/window at a time. Switch into
    # an <iframe> before using its elements, and switch back afterwards.
    # =====================================================================

    def switch_to_frame(self, locator):
        """Wait for the iframe and switch into it."""
        self.wait.until(EC.frame_to_be_available_and_switch_to_it(locator))

    def switch_to_default_content(self):
        """Leave any iframe and go back to the main page."""
        self.driver.switch_to.default_content()

    def switch_to_new_window(self):
        """Switch to the most recently opened tab or window."""
        newest_window = self.driver.window_handles[-1]
        self.driver.switch_to.window(newest_window)

    def switch_to_window(self, index):
        """Switch by position: 0 is the first tab that was opened."""
        self.driver.switch_to.window(self.driver.window_handles[index])

    def close_window(self):
        """Close only the current tab. (driver.quit() closes the whole browser.)"""
        self.driver.close()

    # =====================================================================
    # 11. ALERTS (JavaScript alert / confirm / prompt pop-ups)
    # =====================================================================

    def accept_alert(self):
        """Click OK."""
        self.wait.until(EC.alert_is_present()).accept()

    def dismiss_alert(self):
        """Click Cancel."""
        self.wait.until(EC.alert_is_present()).dismiss()

    def alert_text(self):
        return self.wait.until(EC.alert_is_present()).text

    # =====================================================================
    # 12. SCREENSHOTS
    # =====================================================================

    def take_screenshot(self, path):
        self.driver.save_screenshot(str(path))
