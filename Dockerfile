# Test runner image: Python 3.13 + Google Chrome + Firefox ESR + the suite's dependencies.
# Every machine (your Mac, Jenkins, any CI) runs the tests with exactly the same versions.
#
#   docker compose run --rm tests                    # whole suite, headless Chrome (see docker-compose.yml)
#   docker compose run --rm tests -m smoke -n 2      # extra args go straight to pytest
#   docker build -t eventhub-bdd-tests . && docker run --rm --env-file .env --shm-size=2g eventhub-bdd-tests
#
# Google Chrome is only published for amd64 Linux. On Apple Silicon the image runs under emulation
# (docker-compose.yml sets platform: linux/amd64), which works but is slower than running natively.
FROM python:3.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Browsers. Chrome from Google's apt repo, Firefox ESR from Debian; fonts so pages render normally.
RUN apt-get update \
    && apt-get install -y --no-install-recommends wget gnupg ca-certificates fonts-liberation \
    && wget -qO- https://dl.google.com/linux/linux_signing_key.pub \
        | gpg --dearmor -o /usr/share/keyrings/google-chrome.gpg \
    && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/google-chrome.gpg] http://dl.google.com/linux/chrome/deb/ stable main" \
        > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends google-chrome-stable firefox-esr \
    && apt-get purge -y wget gnupg && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Dependencies first: this layer stays cached until requirements.txt changes.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Download chromedriver + geckodriver now (Selenium Manager), so test runs don't fetch them every time.
RUN SM=$(python -c "import selenium, pathlib; print(pathlib.Path(selenium.__file__).parent / 'webdriver/common/linux/selenium-manager')") \
    && "$SM" --browser chrome >/dev/null \
    && "$SM" --browser firefox >/dev/null

COPY . .

# No screen in a container: always headless. Credentials are passed in at run time, never baked in.
ENV HEADLESS=true BROWSER=chrome
ENTRYPOINT ["pytest", "--headless"]
CMD []
