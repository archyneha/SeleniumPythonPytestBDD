"""Global fixtures and hooks: browser lifecycle, CLI options, screenshots on failure."""
from datetime import datetime

import pytest

from config import settings
from utils.driver_factory import create_driver


def pytest_addoption(parser):
    parser.addoption("--browser", default=settings.BROWSER,
                     help="chrome | firefox | edge (default from .env)")
    parser.addoption("--headless", action="store_true", default=settings.HEADLESS,
                     help="run the browser headless")


@pytest.fixture(scope="session")
def credentials():
    if not settings.USERNAME or not settings.PASSWORD:
        pytest.fail("Set EVENTHUB_USERNAME and EVENTHUB_PASSWORD in .env or the environment")
    return {"username": settings.USERNAME, "password": settings.PASSWORD}


@pytest.fixture
def driver(request):
    drv = create_driver(request.config.getoption("--browser"),
                        request.config.getoption("--headless"))
    request.node._driver = drv
    yield drv
    drv.quit()


def _save_screenshot(item, label: str):
    drv = getattr(item, "_driver", None)
    if drv is None:
        return None
    settings.SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    name = f"{item.name}_{label}_{datetime.now():%Y%m%d_%H%M%S}.png"
    path = settings.SCREENSHOT_DIR / "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
    drv.save_screenshot(str(path))
    return path


def pytest_bdd_step_error(request, feature, scenario, step, step_func, step_func_args, exception):
    path = _save_screenshot(request.node, "step_failed")
    if path:
        print(f"\nStep failed: '{step.name}' — screenshot: {path}")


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
