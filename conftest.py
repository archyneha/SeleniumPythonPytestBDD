"""Global fixtures and hooks: browser lifecycle, CLI options, screenshots on failure.

Hooks and fixtures are listed in the order they run. Fixtures are created when a step first
asks for them, so they sit between the scenario's start and end hooks.
"""
import os
from datetime import datetime

import allure
import pytest

from config import settings
from utils.data_loader import load_json
from utils.driver_factory import create_driver
from utils.log_manager import LogManager

log = LogManager.get_logger("tests")


# Predefined pytest hook: pytest calls it once at startup so we can register custom
# command-line options. Values come from the CLI if given, otherwise from .env (settings).
def pytest_addoption(parser):
    parser.addoption("--browser", default=settings.BROWSER,
                     help="chrome | firefox | edge (default from .env)")
    parser.addoption("--headless", action="store_true", default=settings.HEADLESS,
                     help="run the browser headless")


# Predefined pytest hook: runs once at startup, after conftest is imported. Routes our
# console logs through pytest's logging plugin (live logs, "Captured log", caplog).
def pytest_configure(config):
    LogManager().use_pytest_logging()


# Predefined pytest-bdd hook: runs before the first step; marks the scenario start in the log.
def pytest_bdd_before_scenario(request, feature, scenario):
    log.info("===== START scenario: %s (feature: %s) =====", scenario.name, feature.name)


# Custom fixture (function scope, the default): every scenario gets a fresh browser.
# `request` is a predefined pytest fixture giving access to CLI options (request.config)
# and the current test item (request.node).
# Code before `yield` is setup (open the browser); code after `yield` is teardown (close it).
@pytest.fixture
def driver(request):
    drv = create_driver(request.config.getoption("--browser"),
                        request.config.getoption("--headless"))
    request.node._driver = drv  # hooks can't take fixtures, so they read the driver from here
    yield drv
    drv.quit()


# Custom fixture (session scope): runs once per test run, the first time a step asks for
# `credentials`, and the same dict is reused after that. Fails fast if .env has no username/password.
@pytest.fixture(scope="session")
def credentials():
    if not settings.USERNAME or not settings.PASSWORD:
        pytest.fail("Set EVENTHUB_USERNAME and EVENTHUB_PASSWORD in .env or the environment")
    return {"username": settings.USERNAME, "password": settings.PASSWORD}


# Custom fixture (session scope): the contents of src/data/test_data.json, loaded once per run.
# Steps read input values and expected messages from it instead of hard-coding them.
@pytest.fixture(scope="session")
def test_data():
    return load_json("test_data")


def _save_screenshot(item, label: str):
    drv = getattr(item, "_driver", None)
    if drv is None:
        return None
    settings.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    worker = os.getenv("PYTEST_XDIST_WORKER", "main")  # gw0, gw1, ... under pytest -n
    name = f"{item.name}_{label}_{worker}_{datetime.now():%Y%m%d_%H%M%S_%f}.png"
    path = settings.SCREENSHOT_DIR / "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
    drv.save_screenshot(str(path))
    return path


# Predefined pytest-bdd hook: called automatically when a Given/When/Then step raises
# an exception. Saves a PNG screenshot to reports/screenshots/ while the browser is still open.
def pytest_bdd_step_error(request, feature, scenario, step, step_func, step_func_args, exception):
    log.error("Step failed: '%s' in scenario '%s': %s", step.name, scenario.name, exception)
    path = _save_screenshot(request.node, "step_failed")
    if path:
        log.info("Screenshot saved: %s", path)
        print(f"\nStep failed: '{step.name}' — screenshot: {path}")
        # Same screenshot plus the page URL, attached to the failed scenario in the Allure report.
        allure.attach.file(str(path), name="Failure screenshot",
                           attachment_type=allure.attachment_type.PNG)
        allure.attach(request.node._driver.current_url, name="Page URL",
                      attachment_type=allure.attachment_type.URI_LIST)


# Predefined pytest-bdd hook: runs after the last step, pass or fail; marks the scenario end.
def pytest_bdd_after_scenario(request, feature, scenario):
    log.info("===== END scenario: %s =====", scenario.name)


# Predefined pytest hook: called for each test phase (setup, call, teardown) to build its report.
# hookwrapper=True runs this around pytest's own hook; after `yield` the report is ready, and on
# a failed "call" phase we attach a screenshot and the current URL to the pytest-html report.
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        drv = getattr(item, "_driver", None)
        html = item.config.pluginmanager.getplugin("html")
        if drv is not None and html is not None:
            extras = getattr(report, "extras", [])
            extras.append(html.extras.image(drv.get_screenshot_as_base64(), "Failure screenshot"))
            extras.append(html.extras.url(drv.current_url))
            report.extras = extras


# Predefined pytest hook: runs once at the end of the run. Writes environment.properties into
# the Allure results folder so the report's "Environment" panel shows browser and URL.
# Skipped on xdist workers (gw0, gw1, ...) so only the main process writes it.
def pytest_sessionfinish(session):
    alluredir = session.config.getoption("--alluredir", default=None)
    if not alluredir or os.getenv("PYTEST_XDIST_WORKER"):
        return
    os.makedirs(alluredir, exist_ok=True)
    with open(os.path.join(alluredir, "environment.properties"), "w") as f:
        f.write(f"Browser={session.config.getoption('--browser')}\n"
                f"Headless={session.config.getoption('--headless')}\n"
                f"Base.URL={settings.BASE_URL}\n")
