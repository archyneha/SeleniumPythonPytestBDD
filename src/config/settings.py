"""Central configuration. Values come from environment variables / .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]  # project root: src/config/settings.py -> root
load_dotenv(ROOT_DIR / ".env")


def _bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


BASE_URL = os.getenv("BASE_URL", "https://eventhub.rahulshettyacademy.com").rstrip("/")
USERNAME = os.getenv("EVENTHUB_USERNAME", "")
PASSWORD = os.getenv("EVENTHUB_PASSWORD", "")
BROWSER = os.getenv("BROWSER", "chrome").lower()
HEADLESS = _bool(os.getenv("HEADLESS", "false"))
EXPLICIT_WAIT = int(os.getenv("EXPLICIT_WAIT", "15"))
PAGE_LOAD_TIMEOUT = int(os.getenv("PAGE_LOAD_TIMEOUT", "60"))
SCREENSHOT_DIR = ROOT_DIR / "reports" / "screenshots"
LOG_DIR = ROOT_DIR / "logs"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
