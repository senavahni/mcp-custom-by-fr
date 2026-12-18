"""CRAWL_ALLOWED_HOURS (TASK-25 §4): parsing jendela jam dan penolakan di luar jam."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from mcp_marketing.core.errors import RateLimited
from mcp_marketing.services.browser.crawl_hours import OutsideCrawlHours, ensure_crawl_allowed
from mcp_marketing.utils.hours import parse_windows, seconds_until_allowed


def _at(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 18, hour, minute)


def test_parse_windows() -> None:
    assert parse_windows("") == ()
    assert parse_windows(" 13-17 , 08-12 ") == ((8, 12), (13, 17))
    assert parse_windows("0-24") == ((0, 24),)


@pytest.mark.parametrize("spec", ["8", "08-08", "17-08", "08-25", "pagi", "08-12;13-17"])
def test_parse_windows_rejects_invalid(spec: str) -> None:
    with pytest.raises(ValueError):
        parse_windows(spec)


def test_seconds_until_allowed() -> None:
    windows = parse_windows("08-12,13-17")
    assert seconds_until_allowed((), _at(3)) == 0
    assert seconds_until_allowed(windows, _at(8)) == 0
    assert seconds_until_allowed(windows, _at(11, 59)) == 0
    assert seconds_until_allowed(windows, _at(12)) == 3600  # istirahat siang
    assert seconds_until_allowed(windows, _at(17)) == 15 * 3600  # besok jam 08
    assert seconds_until_allowed(windows, _at(7, 30)) == 1800


def _settings(hours: str) -> SimpleNamespace:
    return SimpleNamespace(
        browser=SimpleNamespace(crawl_allowed_hours=hours), timezone="Asia/Jakarta"
    )


def test_ensure_crawl_allowed_uses_local_timezone() -> None:
    noon_jakarta = datetime(2026, 12, 18, 5, 0, tzinfo=UTC)  # 12:00 WIB
    ensure_crawl_allowed(_settings("12-13"), noon_jakarta)
    with pytest.raises(OutsideCrawlHours) as err:
        ensure_crawl_allowed(_settings("13-14"), noon_jakarta)
    assert isinstance(err.value, RateLimited)
    assert err.value.retry_in_s == 3600
    assert err.value.to_structured()["details"] == {"reason": "CRAWL_HOURS", "retry_in_s": 3600}
