"""LogManager: one shared logging setup for the whole framework (singleton).

Every log record goes to two places:
  - the console (stdout)
  - logs/test_execution.log (appended across runs)

Usage:
    from utils.log_manager import LogManager
    log = LogManager.get_logger(__name__)
    log.info("Clicking %s", locator)

LogManager() always returns the same instance, and its handlers are attached only
once, so calling it from many modules never duplicates log lines.

Under pytest, conftest calls use_pytest_logging(): console output then goes through
pytest's logging plugin (live logs, "Captured log" on failure, caplog) instead.
"""
import logging
import os
import sys
import threading

from config import settings

ROOT_LOGGER_NAME = "eventhub"
LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(worker)-6s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class _WorkerFilter(logging.Filter):
    """Adds %(worker)s to every record: the pytest-xdist worker id (gw0, gw1, ...) or
    "main" for a serial run, so interleaved lines from parallel workers can be told apart."""

    def filter(self, record):
        record.worker = os.getenv("PYTEST_XDIST_WORKER", "main")
        return True


class _ConsoleHandler(logging.StreamHandler):
    """Writes to whatever sys.stdout is *now*. pytest swaps sys.stdout per test to
    capture output; a plain StreamHandler would keep a stale (possibly closed) stream."""

    @property
    def stream(self):
        return sys.stdout

    @stream.setter
    def stream(self, _value):
        pass  # ignore the stream StreamHandler.__init__ tries to set


class LogManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        # Double-checked locking: cheap check first, lock only for the first creation.
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    instance = super().__new__(cls)
                    instance._configure()
                    cls._instance = instance
        return cls._instance

    def _configure(self):
        settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
        self.log_file = settings.LOG_DIR / "test_execution.log"

        self._root = logging.getLogger(ROOT_LOGGER_NAME)
        self._root.setLevel(settings.LOG_LEVEL)
        self._root.propagate = False  # don't also print through the root logger / pytest's handlers

        formatter = logging.Formatter(LOG_FORMAT, DATE_FORMAT)

        console = _ConsoleHandler()
        console.setFormatter(formatter)

        file_handler = logging.FileHandler(self.log_file, mode="a", encoding="utf-8")
        file_handler.setFormatter(formatter)

        for handler in (console, file_handler):
            handler.addFilter(_WorkerFilter())

        self._root.addHandler(console)
        self._root.addHandler(file_handler)
        self._console = console

    def use_pytest_logging(self):
        """Hand console output over to pytest's logging plugin (called from conftest).

        Removes our own console handler and lets records propagate to the root logger,
        where pytest's handlers pick them up: live logs (log_cli), the "Captured log"
        section of failure reports, and the caplog fixture. The file handler stays, so
        logs/test_execution.log is written exactly as before. Safe to call more than once.
        """
        self._root.removeHandler(self._console)
        self._root.propagate = True

    def logger(self, name: str | None = None) -> logging.Logger:
        """Child logger under 'eventhub' so it shares the console and file handlers."""
        if not name:
            return self._root
        return self._root.getChild(name)

    @classmethod
    def get_logger(cls, name: str | None = None) -> logging.Logger:
        return cls().logger(name)
