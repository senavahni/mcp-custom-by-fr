"""Warning operasional berkala (TASK-24), dijalankan job `ops_watch` tiap 15 menit.

Tiap kondisi menulis satu log `warning` dengan nama event tetap, supaya mudah dicari dan dipasang
alert: `ops.outbox_backlog`, `ops.cache_miss_high`, `ops.job_failing`, `ops.gateway_degraded`.
Output tool yang dipotong keras dicatat langsung oleh pipeline (`tool.output_hard_truncated`).
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text

from mcp_marketing.core.logging import get_logger
from mcp_marketing.server.readiness import OUTBOX_BACKLOG_WARN, UPSTREAM_TIMEOUT_S
from mcp_marketing.server.registry import all_tools
from mcp_marketing.server.services import Services
from mcp_marketing.tools import load_all

log = get_logger(__name__)

CACHE_MISS_WARN = 0.8
CACHE_MIN_CALLS = 20
JOB_FAIL_WARN = 3

_OUTBOX_SQL = text("SELECT count(*) FROM mcp.webhook_outbox WHERE status = 'pending'")
_CACHE_SQL = text(
    "SELECT tool, count(*) FILTER (WHERE status = 'cached') AS hits, count(*) AS total "
    "FROM mcp.tool_calls WHERE created_at > now() - interval '1 hour' "
    "AND status IN ('ok', 'cached') AND tool = ANY(:tools) GROUP BY tool"
)
_JOB_FAIL_SQL = text(
    "SELECT kind, count(*) AS failed FROM mcp.jobs "
    "WHERE status = 'failed' AND finished_at > now() - interval '1 hour' "
    "GROUP BY kind HAVING count(*) >= :n"
)


@dataclass(frozen=True)
class OpsWarning:
    event: str
    detail: dict[str, Any]


def cacheable_tools() -> list[str]:
    """Tool baca yang memakai cache hasil (`cache_ttl_s`)."""
    load_all()
    return sorted(s.name for s in all_tools() if s.cache_ttl_s and not s.writes)


async def _rows(services: Services, sql: Any, **params: Any) -> list[Any]:
    async with services.db.session() as session:
        return list((await session.execute(sql, params)).all())


async def _outbox(services: Services) -> list[OpsWarning]:
    pending = int((await _rows(services, _OUTBOX_SQL))[0][0])
    if pending <= OUTBOX_BACKLOG_WARN:
        return []
    return [OpsWarning("ops.outbox_backlog", {"pending": pending, "limit": OUTBOX_BACKLOG_WARN})]


async def _cache(services: Services) -> list[OpsWarning]:
    warnings = []
    for row in await _rows(services, _CACHE_SQL, tools=cacheable_tools()):
        total = int(row.total)
        miss_rate = 1 - int(row.hits) / total
        if total >= CACHE_MIN_CALLS and miss_rate > CACHE_MISS_WARN:
            detail = {"tool": row.tool, "calls": total, "miss_rate": round(miss_rate, 2)}
            warnings.append(OpsWarning("ops.cache_miss_high", detail))
    return warnings


async def _jobs(services: Services) -> list[OpsWarning]:
    rows = await _rows(services, _JOB_FAIL_SQL, n=JOB_FAIL_WARN)
    return [
        OpsWarning("ops.job_failing", {"kind": r.kind, "failed_1h": int(r.failed)}) for r in rows
    ]


async def _gateway(services: Services) -> list[OpsWarning]:
    if services.llm is None:
        return []
    try:
        await asyncio.wait_for(services.llm.list_models(), timeout=UPSTREAM_TIMEOUT_S)
    except Exception as exc:  # noqa: BLE001 - Gateway gagal dilaporkan sebagai warning
        return [OpsWarning("ops.gateway_degraded", {"error": type(exc).__name__})]
    return []


async def collect_warnings(services: Services) -> list[OpsWarning]:
    warnings: list[OpsWarning] = []
    for check in (_outbox, _cache, _jobs, _gateway):
        warnings.extend(await check(services))
    for warning in warnings:
        log.warning(warning.event, **warning.detail)
    return warnings
