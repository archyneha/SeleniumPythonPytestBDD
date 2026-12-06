"""Reusable Selenium actions: find, click, type, read, waits, mouse, dropdowns,
frames, windows, alerts, scrolling and JavaScript. Page objects call these
through `self.actions` instead of using the driver directly."""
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


class Actions:
    def __init__(self, driver, timeout=settings.EXPLICIT_WAIT):
        self.driver = driver
        self.timeout = timeout
        self.log = LogManager.get_logger("actions")
        self.wait = WebDriverWait(driver, timeout, poll_frequency=0.25,
                                  ignored_exceptions=[StaleElementReferenceException])

    # ==================== waits ====================
    def wait_until(self, condition, message=""):
        """Wait until condition() is truthy and return its value. Raises on timeout."""
        return self.wait.until(lambda _: condition(), message=message)

    def wait_until_or_false(self, condition):
        """Wait until condition() is truthy and return its value. False on timeout."""
        try:
            return self.wait_until(condition)
        except TimeoutException:
            return False

    def wait_for_visible(self, locator):
        return self.wait.until(EC.visibility_of_element_located(locator),
                               message=f"Element not visible: {locator}")

    def wait_for_clickable(self, locator):
        return self.wait.until(EC.element_to_be_clickable(locator),
                               message=f"Element not clickable: {locator}")

    def wait_for_present(self, locator):
        return self.wait.until(EC.presence_of_element_located(locator),
                               message=f"Element not present: {locator}")

    def wait_for_invisible(self, locator):
        return self.wait.until(EC.invisibility_of_element_located(locator),
                               message=f"Element still visible: {locator}")

    def wait_for_elements(self, locator, message=""):
        """Wait until at least one element matches and return all of them."""
        return self.wait_until(lambda: self.find_elements(locator),
                               message or f"No elements found: {locator}")

    def wait_for_text_in_element(self, locator, text):
        return self.wait.until(EC.text_to_be_present_in_element(locator, text),
                               message=f"Text {text!r} not found in {locator}")

    def wait_for_page_ready(self):
        self.wait_until(lambda: self.execute_js("return document.readyState") == "complete",
                        "Page did not finish loading")

    # ==================== navigation ====================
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
        return bool(self.wait_until_or_false(
            lambda: self.current_url.rstrip("/") == url.rstrip("/")))

    def wait_for_url_contains(self, text, message=""):
        self.wait_until(lambda: text in self.current_url,
                        message or f"URL never contained {text!r}")

    def wait_for_url_matching(self, pattern):
        return bool(self.wait_until_or_false(
            lambda: re.search(pattern, self.current_url.rstrip("/"))))

    def wait_for_title_contains(self, text):
        return bool(self.wait_until_or_false(lambda: text.lower() in self.title.lower()))

    # ==================== find ====================
    def find(self, locator):
        """Find a visible element (waits)."""
        return self.wait_for_visible(locator)

    def find_elements(self, locator):
        """Find all matching elements right now (no wait)."""
        return self.driver.find_elements(*locator)

    def find_child_elements(self, parent, locator):
        return parent.find_elements(*locator)

    def is_present(self, locator):
        """True if the element exists in the DOM right now (no wait)."""
        return len(self.find_elements(locator)) > 0

    def is_visible(self, locator, timeout=None):
        try:
            WebDriverWait(self.driver, timeout or self.timeout).until(
                EC.visibility_of_element_located(locator))
            return True
        except TimeoutException:
            return False

    def is_enabled(self, locator):
        return self.find(locator).is_enabled()

    def is_selected(self, locator):
        return self.find(locator).is_selected()

    def count(self, locator):
        return len(self.find_elements(locator))

    # ==================== click / type ====================
    def click(self, locator):
        """Scroll to the element and click it. Uses a JS click if something covers it."""
        self.log.info("Click: %s", locator)
        for attempt in range(1, 4):  # retry if the page re-renders the element
            try:
                element = self.wait_for_clickable(locator)
                self.scroll_to(element)
                element.click()
                return
            except ElementClickInterceptedException:
                self.log.warning("Click intercepted on %s, falling back to JS click", locator)
                self.js_click(self.find(locator))
                return
            except StaleElementReferenceException:
                self.log.warning("Stale element on %s (attempt %d/3), retrying", locator, attempt)
                continue
            except TimeoutException:
                self.log.error("Click failed, element not clickable: %s", locator)
                raise
        self.log.error("Could not click %s after 3 attempts", locator)
        raise AssertionError(f"Could not click {locator}")

    def type(self, locator, text):
        """Clear the field and type text."""
        for _ in range(3):  # retry if the page re-renders the element
            try:
                element = self.find(locator)
                element.clear()
                element.send_keys(text)
                if element.get_attribute("value") == text:
                    return
            except StaleElementReferenceException:
                continue
        raise AssertionError(f"Could not type into {locator}")

    def clear(self, locator):
        self.find(locator).clear()

    def press_key(self, locator, key):
        """e.g. press_key(SEARCH_INPUT, Keys.ENTER)"""
        self.find(locator).send_keys(key)

    def press_enter(self, locator):
        self.press_key(locator, Keys.ENTER)

    def submit(self, locator):
        self.find(locator).submit()

    # ==================== read ====================
    def text_of(self, locator):
        return self.find(locator).text.strip()

    def texts_of(self, locator):
        """Texts of all matching elements right now (blank ones skipped)."""
        return [el.text.strip() for el in self.find_elements(locator) if el.text.strip()]

    def wait_for_texts(self, locator, message=""):
        """Wait until matching elements have text and return those texts."""
        return self.wait_until(lambda: self.texts_of(locator),
                               message or f"No text found for: {locator}")

    def child_text(self, parent, locator):
        """Text of the first matching child, or '' if there is none."""
        children = self.find_child_elements(parent, locator)
        return children[0].text.strip() if children else ""

    def attribute_of(self, locator, name):
        return self.find(locator).get_attribute(name)

    def value_of(self, locator):
        return self.attribute_of(locator, "value")

    # ==================== mouse ====================
    def hover(self, locator):
        ActionChains(self.driver).move_to_element(self.find(locator)).perform()

    def double_click(self, locator):
        self.log.info("Double-click: %s", locator)
        ActionChains(self.driver).double_click(self.find(locator)).perform()

    def right_click(self, locator):
        self.log.info("Right-click: %s", locator)
        ActionChains(self.driver).context_click(self.find(locator)).perform()

    def drag_and_drop(self, source, target):
        ActionChains(self.driver).drag_and_drop(self.find(source), self.find(target)).perform()

    # ==================== dropdowns (<select>) ====================
    def select_by_text(self, locator, text):
        Select(self.find(locator)).select_by_visible_text(text)

    def select_by_value(self, locator, value):
        Select(self.find(locator)).select_by_value(value)

    def select_by_index(self, locator, index):
        Select(self.find(locator)).select_by_index(index)

    def selected_option_text(self, locator):
        return Select(self.find(locator)).first_selected_option.text.strip()

    # ==================== checkboxes ====================
    def check(self, locator):
        if not self.is_selected(locator):
            self.click(locator)

    def uncheck(self, locator):
        if self.is_selected(locator):
            self.click(locator)

    # ==================== scroll / JavaScript ====================
    def execute_js(self, script, *args):
        return self.driver.execute_script(script, *args)

    def scroll_to(self, element):
        self.execute_js("arguments[0].scrollIntoView({block: 'center'});", element)

    def scroll_to_element(self, locator):
        self.scroll_to(self.find(locator))

    def scroll_to_top(self):
        self.execute_js("window.scrollTo(0, 0);")

    def scroll_to_bottom(self):
        self.execute_js("window.scrollTo(0, document.body.scrollHeight);")

    def js_click(self, element):
        self.log.info("JS click: <%s> %r", element.tag_name, element.text.strip()[:50])
        self.execute_js("arguments[0].click();", element)

    # ==================== frames / windows ====================
    def switch_to_frame(self, locator):
        self.wait.until(EC.frame_to_be_available_and_switch_to_it(locator))

    def switch_to_default_content(self):
        self.driver.switch_to.default_content()

    def switch_to_new_window(self):
        """Switch to the most recently opened tab/window."""
        self.driver.switch_to.window(self.driver.window_handles[-1])

    def switch_to_window(self, index):
        self.driver.switch_to.window(self.driver.window_handles[index])

    def close_window(self):
        self.driver.close()

    # ==================== alerts ====================
    def accept_alert(self):
        self.wait.until(EC.alert_is_present()).accept()

    def dismiss_alert(self):
        self.wait.until(EC.alert_is_present()).dismiss()

    def alert_text(self):
        return self.wait.until(EC.alert_is_present()).text

    # ==================== screenshots ====================
    def take_screenshot(self, path):
        self.driver.save_screenshot(str(path))
