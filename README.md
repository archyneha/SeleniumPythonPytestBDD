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

## CI

Both CI setups run **headless**, read credentials from the CI's secret store (never from Git), run in
parallel (`-n`), retry a failed scenario once (`--reruns 1`, via pytest-rerunfailures), and publish
`reports/report.html`, `reports/junit.xml`, failure screenshots and logs.

### GitHub Actions (`.github/workflows/e2e.yml`)
Runs on push to `main`/`develop`, on pull requests, and manually (*Actions → E2E Tests → Run workflow*).

- **Secrets**: add `EVENTHUB_USERNAME` and `EVENTHUB_PASSWORD` under *Settings → Secrets and variables → Actions*.
  Optional repository variable `BASE_URL`.
- **Matrix**: pull requests run Chrome only with `-m smoke`; pushes run the whole suite on Chrome **and** Firefox.
  Manual runs let you choose the browser and a marker expression.
- **Reports**: a pass/fail summary on the run page, `html-report-<browser>` artifact (report + JUnit XML),
  and `failure-artifacts-<browser>` (screenshots + logs) when something fails.

### Jenkins (auto-created jobs)
Each `*.groovy` file in `jenkins/pipelines/` becomes a Pipeline job named `eventhub-bdd-<file>`:

- `smoke.groovy` → `eventhub-bdd-smoke`: polls Git every 5 minutes, runs `-m smoke` on headless Chrome.
- `sanity.groovy` → `eventhub-bdd-sanity`: weekdays at about 13:00, runs `-m sanity` (smoke + key happy paths
  and one negative per feature), with parameters `BROWSER`, `WORKERS`, `RERUNS` and `BASE_URL`.
- `regression.groovy` → `eventhub-bdd-regression`: weekdays at about 02:00, with parameters `BROWSER`,
  `MARKERS`, `WORKERS`, `RERUNS` and `BASE_URL`.

Each build publishes **Test Results** (JUnit: per-scenario results and trend graph) and archives
`report.html`, `junit.xml`, `screenshots/` and `logs/` as build artifacts.

The **seed job** (`jenkins/seed/Jenkinsfile` + `jenkins/seed/jobs.groovy`) polls Git every 2 minutes and keeps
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

## CD (continuous delivery)

This repo holds tests, not the app, so "delivery" means acting as the **quality gate** that decides
whether an app version moves to the next environment.

### Release gate (`jenkins/pipelines/release-gate.groovy` → `eventhub-bdd-release-gate`)
Promotes one app version through the environments, with the tests deciding at each step:

```
Deploy QA → full regression → [approval] → Deploy Staging → smoke → [approval] → Deploy Production → smoke
                                                                                       └─ fails → roll back
```

- **Started by** the app's build pipeline (`build job: 'eventhub-bdd-release-gate', parameters: [string(name: 'APP_VERSION', value: '1.4.0')]`) or by hand with *Build with Parameters*.
- **Deploying** is delegated to the app's own deploy job (`DEPLOY_JOB`, called with `APP_VERSION` and `TARGET_ENV`). Left empty, the gate tests the environments as they are, which is how it runs against the public EventHub site.
- **Approvals** wait up to a day without holding an executor (`agent none`); `APPROVERS` limits who can approve.
- **Rollback**: if production smoke fails and `ROLLBACK_VERSION` is set, the previous version is redeployed.
- Production runs only `@smoke` scenarios, which only read pages, so they never create data there.
- Each environment has its own credential ID (the `CREDENTIALS` map at the top of the file); all point to `eventhub-test-user` for now.
- One release at a time: a newer build queues until the current one finishes. Needs the **Pipeline: Input Step** plugin (part of the standard Pipeline plugins).
