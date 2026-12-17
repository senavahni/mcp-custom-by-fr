"""TASK-24: `/health/ready` membedakan ok, degraded, dan down."""

from __future__ import annotations

import dataclasses
from typing import Any

import httpx
import pytest

from mcp_marketing.server import readiness as readiness_mod
from mcp_marketing.server.readiness import Readiness, dashboard_health_url
from mcp_marketing.server.services import Services
from mcp_marketing.worker.queue import JobQueue


class FakeLlm:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.calls = 0

    async def list_models(self) -> list[str]:
        self.calls += 1
        if self.fail:
            raise ConnectionError("gateway mati")
        return ["m1", "m2"]


def _mode(services: Services, *, standalone: bool, **changes: Any) -> Services:
    settings = services.settings.model_copy(update={"standalone": standalone})
    return dataclasses.replace(services, settings=settings, **changes)


async def _beat(services: Services) -> None:
    await JobQueue(services.db).worker_beat("w-ready", ["noop"], 0)


async def test_ok_when_worker_alive_and_nothing_backed_up(services: Services) -> None:
    await _beat(services)
    code, body = await Readiness(_mode(services, standalone=True)).check()
    assert code == 200 and body["status"] == "ok" and body["db"] is True
    assert body["checks"]["worker"]["alive"] == 1
    assert body["checks"]["outbox"]["pending"] == 0
    assert body["checks"]["gateway"] == {"ok": True, "enabled": False}


async def test_degraded_without_live_worker(services: Services) -> None:
    code, body = await Readiness(_mode(services, standalone=True)).check()
    assert code == 200 and body["status"] == "degraded"
    assert body["degraded"] == ["worker"]
    assert body["checks"]["worker"]["last_beat_s"] is None


async def test_worker_gone_removes_heartbeat(services: Services) -> None:
    await _beat(services)
    await JobQueue(services.db).worker_gone("w-ready")
    _, body = await Readiness(_mode(services, standalone=True)).check()
    assert body["checks"]["worker"]["alive"] == 0


async def test_degraded_when_outbox_backlog(
    services: Services, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _beat(services)
    monkeypatch.setattr(readiness_mod, "OUTBOX_BACKLOG_WARN", -1)
    _, body = await Readiness(_mode(services, standalone=True)).check()
    assert body["status"] == "degraded" and body["degraded"] == ["outbox"]


async def test_gateway_failure_is_degraded_and_cached(services: Services) -> None:
    await _beat(services)
    llm = FakeLlm(fail=True)
    ready = Readiness(_mode(services, standalone=True, llm=llm))
    _, first = await ready.check()
    _, second = await ready.check()
    assert first["degraded"] == ["gateway"]
    assert first["checks"]["gateway"]["error"] == "ConnectionError"
    assert second["status"] == "degraded" and llm.calls == 1


async def test_gateway_ok_reports_model_count(services: Services) -> None:
    await _beat(services)
    _, body = await Readiness(_mode(services, standalone=True, llm=FakeLlm())).check()
    assert body["status"] == "ok" and body["checks"]["gateway"]["models"] == 2


async def test_dashboard_checked_only_when_integrated(services: Services) -> None:
    await _beat(services)
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(503)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        integrated = _mode(services, standalone=False, http=http)
        _, body = await Readiness(integrated).check()
        _, standalone = await Readiness(_mode(integrated, standalone=True)).check()
    assert body["degraded"] == ["dashboard"] and body["checks"]["dashboard"]["http"] == 503
    assert standalone["status"] == "ok" and len(seen) == 1
    assert seen[0].endswith("/health")


async def test_down_when_database_fails(services: Services) -> None:
    class BrokenDb:
        async def health(self) -> dict[str, Any]:
            raise OSError("db mati")

    code, body = await Readiness(dataclasses.replace(services, db=BrokenDb())).check()  # type: ignore[arg-type]
    assert code == 503 and body == {"status": "down", "db": False, "error": "OSError"}


def test_dashboard_health_url_strips_api_prefix() -> None:
    assert dashboard_health_url("http://localhost:3000/api/v1") == "http://localhost:3000/health"
    assert dashboard_health_url("https://dash.example/api/v1/") == "https://dash.example/health"
