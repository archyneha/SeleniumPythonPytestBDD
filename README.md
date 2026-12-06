# EventHub UI tests — Selenium + Python + pytest-bdd

## Setup
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in EVENTHUB_USERNAME / EVENTHUB_PASSWORD
```
Chrome must be installed; Selenium Manager downloads the matching driver automatically.

## Run
```bash
pytest                       # headed Chrome
pytest --headless            # headless
pytest --browser firefox     # chrome | firefox | edge
pytest -m smoke              # by tag: smoke | login | events | bookings | negative
```

### Parallel runs (pytest-xdist)
```bash
pytest -n auto --headless    # one worker per CPU core
pytest -n 4 --headless       # fixed number of workers
pytest -n 4 -m smoke         # combine with tags / --browser as usual
```
Each scenario opens its own browser, so scenarios are independent and can run on any worker.
Headless is recommended for parallel runs (otherwise one browser window per worker).
The HTML report still collects every worker's results into `reports/report.html`; log lines are
tagged with the worker id (`gw0`, `gw1`, ... or `main` for serial runs), and screenshot names include it too.
HTML report: `reports/report.html` (failure screenshots embedded). Step-failure screenshots: `reports/screenshots/`.

Logs: every click and scenario start/end is logged to the console and appended to `logs/test_execution.log` (level via `LOG_LEVEL` in `.env`, default `INFO`). pytest captures console output; add `-s` to see it live.

## Layout
```
src/
  features/                     Gherkin: login, events, bookings
  step_defs/                    Step definitions (one test_*.py per feature)
  step_defs/conftest.py         Shared steps (login page, logged-in user, title)
  pages/                        Page objects (BasePage holds waits/retries, Header = nav bar)
  config/settings.py            Settings from .env / environment
  utils/driver_factory.py       Browser creation
  utils/log_manager.py          LogManager singleton (console + logs/test_execution.log)
conftest.py                     Fixtures, CLI options, screenshot hooks
pytest.ini                      Adds src/ to the import path
```
