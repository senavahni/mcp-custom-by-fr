"""Batas jam crawl browser (`CRAWL_ALLOWED_HOURS`, TASK-25 §4).

Dicek di `launcher_for`, satu-satunya jalan ke Chrome. Di luar jam, job browser dijeda sampai
jendela berikutnya (runner memakai `retry_in_s`), panggilan langsung menerima `RATE_LIMITED`.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from mcp_marketing.core.errors import RateLimited
from mcp_marketing.utils.hours import parse_windows, seconds_until_allowed
from mcp_marketing.utils.time import now


class OutsideCrawlHours(RateLimited):
    def __init__(self, retry_in_s: int, allowed: str) -> None:
        super().__init__(
            f"Di luar jam crawl ({allowed}); coba lagi dalam {retry_in_s} detik",
            details={"reason": "CRAWL_HOURS", "retry_in_s": retry_in_s},
        )
        self.retry_in_s = retry_in_s


def ensure_crawl_allowed(settings: Any, at: datetime | None = None) -> None:
    spec = settings.browser.crawl_allowed_hours
    windows = parse_windows(spec)
    local = (at or now()).astimezone(ZoneInfo(settings.timezone))
    wait = seconds_until_allowed(windows, local)
    if wait:
        raise OutsideCrawlHours(wait, spec)
