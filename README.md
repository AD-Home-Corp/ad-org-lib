# ad-org-lib

[![Coverage: at least 90%](https://img.shields.io/badge/coverage-%E2%89%A590%25-brightgreen)](COVERAGE.md)

Personal library to hold utilities shared across all projects.

## Requirements

- Python 3.14 or newer
- Google Chrome (Selenium Manager fetches the matching driver)

## Installation

```bash
uv add git+https://github.com/AD-Home-Corp/ad-org-lib
```

## Usage

### Scraper

A small wrapper around Selenium's Chrome driver that waits for elements before using them.

```python
from ad_org_lib.scraper import Scraper

with Scraper(url="https://example.com") as scraper:
    heading = scraper.get_text_from_element("//h1")
    href = scraper.get_link("//a")
    scraper.click_element("//a")
```

#### Options

| Argument       | Default        | Description                                  |
| -------------- | -------------- | -------------------------------------------- |
| `window_size`  | `(1920, 1080)` | Browser window size as `(width, height)`     |
| `headless`     | `True`         | Run Chrome without a visible window          |
| `timeout`      | `10`           | Seconds to wait for an element               |
| `url`          | `None`         | Page to open on start                        |
| `download_dir` | `None`         | Where downloads are saved, replacing files with the same name |

#### Methods

| Method                              | Description                                         |
| ----------------------------------- | --------------------------------------------------- |
| `get_link(xpath)`                   | Return the `href` of a visible element              |
| `click_element(button_xpath)`       | Scroll to an element and click it                   |
| `input_data(data, field_xpath)`     | Type into a field, choose an option or upload a file |
| `get_text_from_element(element_xpath)` | Wait for visible text and return it              |
| `random_sleep(x, y)`                | Pause for a random time between `x` and `y` seconds |
| `close()`                           | Close the browser                                   |

Waits that run out raise Selenium's `TimeoutException` with the XPath in the message.

#### Things to know

- The browser locale is Bulgarian (`bg-BG`).
- Chrome is started with its usual automation indicators turned off.
- PDFs are downloaded instead of opened.
- Closing the browser cancels any download still running.

## Development

```bash
uv sync                 # install dependencies
uv run pytest           # run the tests (Chrome is mocked)
scripts/coverage.sh     # run the tests and update COVERAGE.md
```

The script fails if coverage drops below 90%. Run it after changing code and commit the updated report. See [COVERAGE.md](COVERAGE.md) for the current report.
