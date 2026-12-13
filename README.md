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
pytest -m smoke              # by tag: smoke | sanity | login | events | bookings | negative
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

Allure report (via `allure-pytest-bdd`): every run writes raw results to `reports/allure-results/`
(cleared at the start of each run). Failed scenarios get the screenshot and page URL attached, and the
Environment panel shows browser / headless / base URL. To view it you need the Allure CLI
(`brew install allure`, needs Java):
```bash
allure serve reports/allure-results                                   # build + open in the browser
allure generate reports/allure-results --single-file --clean -o reports/allure-report   # one index.html
```

Logs: every click and scenario start/end is logged to the console and appended to `logs/test_execution.log` (level via `LOG_LEVEL` in `.env`, default `INFO`). pytest captures console output; add `-s` to see it live.

## Test data (data-driven)
Input values and expected messages the scenarios use (wrong password, search text, invalid login cases)
live in `src/data/test_data.json`; steps read them through the `test_data` fixture.

To add an invalid-login case, add an entry under `login.invalid_inputs` in `test_data.json` and its key as a
new row in the `Examples` table of `login.feature`.

## Layout
```
src/
  data/test_data.json           Test data used by the steps
  features/                     Gherkin: login, events, bookings
  step_defs/                    Step definitions (one test_*.py per feature)
  step_defs/conftest.py         Shared steps (login page, logged-in user, title)
  pages/                        Page objects (BasePage holds waits/retries, Header = nav bar)
  config/settings.py            Settings from .env / environment
  utils/data_loader.py          Reads JSON files in data/ (cached)
  utils/driver_factory.py       Browser creation
  utils/log_manager.py          LogManager singleton (console + logs/test_execution.log)
conftest.py                     Fixtures, CLI options, screenshot hooks
pytest.ini                      Adds src/ to the import path
```

## CI

Both CI setups run **headless**, read credentials from the CI's secret store (never from Git), run in
parallel (`-n`), retry a failed scenario once (`--reruns 1`, via pytest-rerunfailures), and publish
`reports/report.html`, `reports/junit.xml`, failure screenshots and logs.

### GitHub Actions (`.github/workflows/e2e.yml`)
Runs on GitHub's cloud machines, so it **runs even when your computer is off**.
There are no push or pull-request triggers; everything runs on cron (GitHub cron is UTC, times below are IST):

| Suite | Schedule (IST, Mon–Fri) | Cron (UTC) | Tests |
|---|---|---|---|
| smoke | 09:00 | `30 3 * * 1-5` | `-m smoke` |
| sanity | 13:00 | `30 7 * * 1-5` | `-m sanity` |
| regression | 02:00 | `30 20 * * 0-4` (evening before) | whole suite |

Each run tests Chrome **and** Firefox in parallel. GitHub only fires schedules from the repo's
**default branch**, so the default branch is set to `develop` (*Settings → General → Default branch*).
Manual runs: *Actions → E2E Tests → Run workflow*, then pick the suite, an optional marker expression
(overrides the suite) and the browser.

- **Secrets**: add `EVENTHUB_USERNAME` and `EVENTHUB_PASSWORD` under *Settings → Secrets and variables → Actions*.
  Optional repository variable `BASE_URL`.
- **Reports**: a pass/fail summary on the run page, `<suite>-html-report-<browser>` artifact (report + JUnit XML),
  `<suite>-allure-report-<browser>` (single-file Allure `index.html` + raw results),
  and `<suite>-failure-artifacts-<browser>` (screenshots + logs) when something fails.
- **Notes**: GitHub may start scheduled runs a few minutes late at busy times, and it pauses schedules in
  public repos after 60 days without any commits (re-enable from the Actions tab).

### Jenkins (auto-created jobs)
Jenkins runs on an always-on cloud server (see *Jenkins on an always-on server* below), so its cron
jobs run even when your own computer is off.

Each `*.groovy` file in `jenkins/pipelines/` becomes a Pipeline job named `eventhub-bdd-<file>`:

- `smoke.groovy` → `eventhub-bdd-smoke`: weekdays at about 09:00, runs `-m smoke` on headless Chrome.
- `sanity.groovy` → `eventhub-bdd-sanity`: weekdays at about 13:00, runs `-m sanity` (smoke + key happy paths
  and one negative per feature), with parameters `BROWSER`, `WORKERS`, `RERUNS` and `BASE_URL`.
- `regression.groovy` → `eventhub-bdd-regression`: weekdays at about 02:00, with parameters `BROWSER`,
  `MARKERS`, `WORKERS`, `RERUNS` and `BASE_URL`.

Each build publishes **Test Results** (JUnit: per-scenario results and trend graph), an **Allure Report**
link (needs the *Allure* Jenkins plugin and an Allure Commandline tool under *Manage Jenkins → Tools*), and archives
`report.html`, `junit.xml`, `screenshots/` and `logs/` as build artifacts.

The **seed job** (`jenkins/seed/Jenkinsfile` + `jenkins/seed/jobs.groovy`) runs hourly (cron) and keeps
the jobs in sync: add a file → job created and built once (so its triggers register); edit → picked up from Git;
delete → job deleted. Only the `develop` branch is built: generated jobs always track `develop`, and the
seed job fails if it is pointed at any other branch.

One-time setup:
1. Plugins: **Pipeline**, **Git**, **Job DSL**, **Credentials Binding**, **JUnit**, **Timestamper**.
2. Job DSL script security: uncheck *Manage Jenkins → Security → "Enable script security for Job DSL scripts"*
   (or approve the script in *In-process Script Approval*).
3. Credentials (the CI vault): *Manage Jenkins → Credentials → System → Global → Add* →
   **Username with password**, ID `eventhub-test-user`. The pipelines bind it to `EVENTHUB_USERNAME` / `EVENTHUB_PASSWORD`.
4. Create the seed job: *New Item → `eventhub-bdd-seed` → Pipeline* → *Pipeline script from SCM* → Git →
   `https://github.com/archyneha/SeleniumPythonPytestBDD.git`, branch `*/develop`,
   *Script Path* `jenkins/seed/Jenkinsfile`. Run it once by hand.

The agent needs Python 3 and Chrome (and Firefox/Edge for those browsers). The pipelines put
`/Library/Frameworks/Python.framework/Versions/3.13/bin` and Homebrew paths on `PATH`; adjust for your agent.

### Jenkins on an always-on server (runs even when your computer is off)
Jenkins only runs scheduled jobs while the machine it is installed on is switched on, and it does not
catch up on runs it missed. So Jenkins is hosted on a **Google Cloud** server, paid for by the
new-customer free trial credit (check the current terms on the Google Cloud free trial page).

1. **Create the server** (*Console → Compute Engine → VM instances → Create instance*):
   - Machine type **e2-medium** (2 vCPU, 4 GB): headless browsers with 2–3 parallel workers need the memory.
   - Region close to you, e.g. `asia-south1` (Mumbai).
   - Boot disk: **Ubuntu 24.04 LTS, x86/64**, 20 GB. Not ARM: Chrome and Edge have no Linux ARM builds.
   - **Reserve a static external IP** (*VPC network → IP addresses*) so the address survives restarts.
2. **Open port 8080** (*VPC network → Firewall → Create rule*): ingress, TCP `8080`, source = your own IP
   (`<your-ip>/32`). SSH works from the console's **SSH** button without opening anything else.
3. **Install everything** (Java 21, Jenkins LTS, Python 3, Chrome, Firefox, Edge, IST timezone, swap):
   click **SSH** on the instance, then
   ```bash
   curl -fsSLO https://raw.githubusercontent.com/archyneha/SeleniumPythonPytestBDD/develop/jenkins/server/setup-ubuntu.sh
   sudo bash setup-ubuntu.sh
   ```
4. **Open** `http://<external-ip>:8080`, unlock with `sudo cat /var/lib/jenkins/secrets/initialAdminPassword`,
   create an admin user, and install the plugins listed in *One-time setup* above.
5. Do *One-time setup* steps 2–4 (Job DSL security, `eventhub-test-user` credential, seed job), then run the
   seed job once by hand. From then on everything is driven by cron:

   | Job | Schedule (IST, Mon–Fri) |
   |---|---|
   | `eventhub-bdd-seed` | hourly |
   | `eventhub-bdd-regression` | ~02:00 |
   | `eventhub-bdd-smoke` | ~09:00 |
   | `eventhub-bdd-sanity` | ~13:00 |

The cron triggers include `TZ=Asia/Kolkata`, so the times hold whatever the server clock is set to. The
pipelines need no other changes on Linux: the macOS paths on `PATH` don't exist there and are ignored.
Stop the Jenkins on your own computer once the server is running, so jobs don't run twice.

**When the free trial ends:** the server stops unless you upgrade the billing account (then e2-medium costs
roughly $25–30/month). Set a **budget alert** (*Billing → Budgets & alerts*) so there are no surprises.
