from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    TimeoutException,
)

from ad_org_lib.scraper import Scraper

MODULE = "ad_org_lib.scraper._scraper"


@pytest.fixture
def chrome():
    with patch(f"{MODULE}.webdriver.Chrome") as mock:
        yield mock.return_value


@pytest.fixture
def wait():
    with patch(f"{MODULE}.WebDriverWait") as mock:
        yield mock.return_value


@pytest.fixture
def scraper(chrome, wait):
    return Scraper()


def args_of(s: Scraper) -> list[str]:
    return s.options.arguments


# --- construction ---


def test_headless_by_default(scraper):
    assert "--headless=new" in args_of(scraper)


def test_headless_can_be_disabled(chrome, wait):
    assert "--headless=new" not in args_of(Scraper(headless=False))


def test_window_size(chrome, wait):
    s = Scraper(window_size=(800, 600))
    assert "--window-size=800,600" in args_of(s)


def test_timeout_passed_to_wait(chrome):
    with patch(f"{MODULE}.WebDriverWait") as w:
        Scraper(timeout=42)
    w.assert_called_once_with(chrome, 42)


def test_no_download_dir_skips_cdp(scraper, chrome):
    chrome.execute_cdp_cmd.assert_not_called()
    prefs = scraper.options.experimental_options["prefs"]
    assert "download.default_directory" not in prefs


def test_download_dir_resolved_and_applied(chrome, wait, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = Scraper(download_dir="downloads")
    expected = str(Path("downloads").resolve())
    prefs = s.options.experimental_options["prefs"]
    assert prefs["download.default_directory"] == expected
    chrome.execute_cdp_cmd.assert_called_once_with(
        "Browser.setDownloadBehavior",
        {"behavior": "allow", "downloadPath": expected},
    )


def test_url_is_opened(chrome, wait):
    Scraper(url="https://example.com")
    chrome.get.assert_called_once_with("https://example.com")


def test_no_url_does_not_navigate(scraper, chrome):
    chrome.get.assert_not_called()


def test_failed_navigation_closes_browser_and_raises(chrome, wait):
    chrome.get.side_effect = RuntimeError("boom")
    with pytest.raises(RuntimeError, match="boom"):
        Scraper(url="https://example.com")
    chrome.quit.assert_called_once()


# --- lifecycle ---


def test_close_quits_driver(scraper, chrome):
    scraper.close()
    chrome.quit.assert_called_once()


def test_context_manager_returns_self_and_closes(chrome, wait):
    with Scraper() as s:
        assert isinstance(s, Scraper)
        chrome.quit.assert_not_called()
    chrome.quit.assert_called_once()


def test_context_manager_closes_on_exception(chrome, wait):
    with pytest.raises(ValueError):
        with Scraper():
            raise ValueError
    chrome.quit.assert_called_once()


# --- random_sleep ---


def test_random_sleep_uses_uniform_value(scraper):
    with patch(f"{MODULE}.random.uniform", return_value=1.5) as uniform, patch(
        f"{MODULE}.time.sleep"
    ) as sleep:
        scraper.random_sleep(1, 2)
    uniform.assert_called_once_with(1, 2)
    sleep.assert_called_once_with(1.5)


# --- get_link ---


def test_get_link_returns_href(scraper, wait):
    wait.until.return_value.get_attribute.return_value = "https://x.test/next"
    assert scraper.get_link("//a") == "https://x.test/next"
    wait.until.return_value.get_attribute.assert_called_once_with("href")


def test_get_link_timeout_has_clear_message(scraper, wait):
    wait.until.side_effect = TimeoutException()
    with pytest.raises(TimeoutException, match="Link not visible: //a"):
        scraper.get_link("//a")


# --- click_element ---


@pytest.mark.parametrize("xpath", [None, ""])
def test_click_requires_xpath(scraper, xpath):
    with pytest.raises(ValueError, match="button_xpath is required"):
        scraper.click_element(xpath)


def test_click_scrolls_then_clicks(scraper, wait, chrome):
    element = wait.until.return_value
    scraper.click_element("//button")
    chrome.execute_script.assert_called_once()
    assert chrome.execute_script.call_args.args[1] is element
    element.click.assert_called_once()


def test_click_falls_back_to_javascript_when_intercepted(scraper, wait, chrome):
    element = wait.until.return_value
    element.click.side_effect = ElementClickInterceptedException()
    scraper.click_element("//button")
    assert chrome.execute_script.call_count == 2
    assert chrome.execute_script.call_args.args == (
        "arguments[0].click();",
        element,
    )


def test_click_timeout_has_clear_message(scraper, wait):
    wait.until.side_effect = TimeoutException()
    with pytest.raises(TimeoutException, match="Element not clickable: //b"):
        scraper.click_element("//b")


# --- input_data ---


def test_input_requires_data(scraper):
    with pytest.raises(ValueError, match="data is required"):
        scraper.input_data(None, "//input")


@pytest.mark.parametrize("xpath", [None, ""])
def test_input_requires_xpath(scraper, xpath):
    with pytest.raises(ValueError, match="field_xpath is required"):
        scraper.input_data("x", xpath)


def test_input_empty_string_is_allowed(scraper, wait):
    field = wait.until.return_value
    field.get_attribute.return_value = "text"
    field.tag_name = "input"
    scraper.input_data("", "//input")
    field.send_keys.assert_called_once_with("")


def test_input_clears_then_types(scraper, wait):
    field = wait.until.return_value
    field.get_attribute.return_value = "text"
    field.tag_name = "input"
    scraper.input_data("hello", "//input")
    field.clear.assert_called_once()
    field.send_keys.assert_called_once_with("hello")


def test_input_file_field_is_not_cleared_or_waited_clickable(scraper, wait):
    field = wait.until.return_value
    field.get_attribute.return_value = "file"
    scraper.input_data("/tmp/report.pdf", "//input[@type='file']")
    assert wait.until.call_count == 1
    field.clear.assert_not_called()
    field.send_keys.assert_called_once_with("/tmp/report.pdf")


def test_input_select_is_not_cleared(scraper, wait):
    field = wait.until.return_value
    field.get_attribute.return_value = None
    field.tag_name = "select"
    scraper.input_data("Option", "//select")
    field.clear.assert_not_called()
    field.send_keys.assert_called_once_with("Option")


def test_input_timeout_has_clear_message(scraper, wait):
    wait.until.side_effect = TimeoutException()
    with pytest.raises(TimeoutException, match="Field not found or not ready: //i"):
        scraper.input_data("x", "//i")


# --- get_text_from_element ---


def test_get_text_returns_wait_result(scraper, wait):
    wait.until.return_value = "Title"
    assert scraper.get_text_from_element("//h1") == "Title"


def test_get_text_condition_strips_text_and_waits_for_content(scraper, wait, chrome):
    scraper.get_text_from_element("//h1")
    condition = wait.until.call_args.args[0]
    chrome.find_element.return_value.text = "  Hello \n"
    assert condition(chrome) == "Hello"
    chrome.find_element.return_value.text = "   "
    assert condition(chrome) == ""  # falsy, so WebDriverWait keeps polling


def test_get_text_timeout_has_clear_message(scraper, wait):
    wait.until.side_effect = TimeoutException()
    with pytest.raises(TimeoutException, match="missing or has no visible text: //h1"):
        scraper.get_text_from_element("//h1")
