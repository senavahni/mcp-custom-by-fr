"""CRAWL_ALLOWED_HOURS: job browser di luar jam dijeda sampai jendela berikutnya, Chrome tak dibuka."""

from __future__ import annotations

from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest

from mcp_marketing.server.services import Services
from mcp_marketing.utils.time import now
from tests.integration.helpers import FakePage
from tests.integration.test_collectors import _prepare, _run_job


def _window_excluding_now(services: Services) -> str:
    hour = now().astimezone(ZoneInfo(services.settings.timezone)).hour
    return f"{hour + 1:02d}-{hour + 2:02d}" if hour < 22 else "00-01"


async def test_browser_job_outside_hours_is_paused(
    services: Services, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        services.settings.browser, "crawl_allowed_hours", _window_excluding_now(services)
    )
    page = FakePage({})
    launcher = _prepare(services, page)
    job = await _run_job(
        services, "web_scrape", {"urls": ["https://93.184.216.34/a"], "respect_robots": False}
    )
    assert job.status == "queued", job.error
    assert job.attempts == 0  # jeda tidak menghabiskan percobaan
    assert job.error is not None and job.error["details"]["reason"] == "CRAWL_HOURS"
    assert job.run_after > now() + timedelta(seconds=30)
    assert page.opened == [] and launcher.sessions == []


async def test_browser_job_inside_hours_runs(
    services: Services, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(services.settings.browser, "crawl_allowed_hours", "00-24")
    url = "https://93.184.216.34/a"
    page = FakePage({url: "<html><body><p>kopi</p></body></html>"})
    _prepare(services, page)
    job = await _run_job(services, "web_scrape", {"urls": [url], "respect_robots": False})
    assert job.status == "succeeded", job.error
    assert page.opened == [url]
