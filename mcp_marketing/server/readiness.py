"""`/health/ready` (TASK-24): status `ok | degraded | down` beserta rincian tiap cek.

- `down` (HTTP 503) hanya bila database gagal; tanpa DB tidak ada yang bisa dilayani.
- `degraded` (HTTP 200): server tetap melayani, tetapi ada bagian yang perlu dilihat operator:
  tidak ada worker hidup, outbox menumpuk, Gateway atau Dashboard tidak menjawab.
- Gateway dan Dashboard di-cache 30 s supaya probe monitor tidak membebani layanan lain.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import text

from mcp_marketing.server.services import Services

WORKER_STALE_S = 60
OUTBOX_BACKLOG_WARN = 50
UPSTREAM_TIMEOUT_S = 3.0
UPSTREAM_CACHE_S = 30.0

_WORKER_SQL = text(
    "SELECT count(*) FILTER (WHERE beat_at > now() - make_interval(secs => :stale)) AS alive, "
    "EXTRACT(EPOCH FROM now() - max(beat_at)) AS last_beat_s FROM mcp.worker_heartbeats"
)
_OUTBOX_SQL = text("SELECT count(*) FROM mcp.webhook_outbox WHERE status = 'pending'")


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    detail: dict[str, Any]


def dashboard_health_url(api_url: str) -> str:
    """Dashboard melayani `/health` di luar prefix `/api/v1`."""
    parts = urlsplit(api_url)
    return f"{parts.scheme}://{parts.netloc}/health"


class _Cached:
    """Hasil cek layanan luar disimpan `ttl` detik."""

    def __init__(self, probe: Callable[[], Awaitable[CheckResult]], ttl: float) -> None:
        self._probe = probe
        self._ttl = ttl
        self._value: CheckResult | None = None
        self._at = 0.0

    async def get(self) -> CheckResult:
        if self._value is None or time.monotonic() - self._at >= self._ttl:
            self._value = await self._probe()
            self._at = time.monotonic()
        return self._value


class Readiness:
    def __init__(self, services: Services, *, cache_s: float = UPSTREAM_CACHE_S) -> None:
        self.services = services
        self._gateway = _Cached(self._probe_gateway, cache_s)
        self._dashboard = _Cached(self._probe_dashboard, cache_s)

    async def check(self) -> tuple[int, dict[str, Any]]:
        try:
            db = await self.services.db.health()
        except Exception as exc:  # noqa: BLE001 - DB gagal = down, jenis error dilaporkan
            return 503, {"status": "down", "db": False, "error": type(exc).__name__}
        checks = {
            "worker": await self._worker(),
            "outbox": await self._outbox(),
            "gateway": await self._gateway_check(),
            "dashboard": await self._dashboard_check(),
        }
        degraded = [name for name, result in checks.items() if not result.ok]
        body: dict[str, Any] = {
            "status": "degraded" if degraded else "ok",
            **db,
            "checks": {name: {"ok": r.ok, **r.detail} for name, r in checks.items()},
        }
        if degraded:
            body["degraded"] = degraded
        return 200, body

    async def _scalar_row(self, sql: Any, **params: Any) -> Any:
        async with self.services.db.session() as session:
            return (await session.execute(sql, params)).first()

    async def _worker(self) -> CheckResult:
        row = await self._scalar_row(_WORKER_SQL, stale=WORKER_STALE_S)
        alive = int(row.alive or 0)
        last = None if row.last_beat_s is None else round(float(row.last_beat_s), 1)
        return CheckResult(alive > 0, {"alive": alive, "last_beat_s": last})

    async def _outbox(self) -> CheckResult:
        pending = int((await self._scalar_row(_OUTBOX_SQL))[0])
        return CheckResult(
            pending <= OUTBOX_BACKLOG_WARN, {"pending": pending, "warn_above": OUTBOX_BACKLOG_WARN}
        )

    async def _gateway_check(self) -> CheckResult:
        if self.services.llm is None:
            return CheckResult(True, {"enabled": False})
        return await self._gateway.get()

    async def _dashboard_check(self) -> CheckResult:
        if self.services.settings.standalone:
            return CheckResult(True, {"enabled": False})
        return await self._dashboard.get()

    async def _probe_gateway(self) -> CheckResult:
        llm = self.services.llm
        assert llm is not None
        try:
            models = await asyncio.wait_for(llm.list_models(), timeout=UPSTREAM_TIMEOUT_S)
        except Exception as exc:  # noqa: BLE001 - Gateway gagal = degraded, bukan crash
            return CheckResult(False, {"enabled": True, "error": type(exc).__name__})
        return CheckResult(True, {"enabled": True, "models": len(models)})

    async def _probe_dashboard(self) -> CheckResult:
        url = dashboard_health_url(self.services.settings.dashboard.dashboard_api_url)
        try:
            resp = await self.services.http.get(url, timeout=UPSTREAM_TIMEOUT_S)
        except Exception as exc:  # noqa: BLE001 - Dashboard gagal = degraded, bukan crash
            return CheckResult(False, {"enabled": True, "error": type(exc).__name__})
        return CheckResult(resp.status_code == 200, {"enabled": True, "http": resp.status_code})
