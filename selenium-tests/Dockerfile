# Selenium test image: Python, pytest, Selenium, Chromium and ChromeDriver,
# plus the AutoLink test cases. Chromium and ChromeDriver come from the same
# Debian packages, so their versions always match.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY conftest.py test_autolink.py ./

ENV CHROME_BIN=/usr/bin/chromium \
    CHROMEDRIVER=/usr/bin/chromedriver \
    BASE_URL=http://autolink-app:4000 \
    SCREENSHOT_DIR=/reports/screenshots \
    HOME=/tmp

# Results go to /reports, which Jenkins mounts from its workspace.
CMD ["pytest", "-v", "-p", "no:cacheprovider", "--junitxml=/reports/report.xml", "-o", "junit_suite_name=autolink-selenium"]
