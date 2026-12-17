"""TASK-24: warning operasional dari job `ops_watch`."""

from __future__ import annotations

import dataclasses

import pytest
from sqlalchemy import text

from mcp_marketing.models import Job, ToolCall
from mcp_marketing.server.services import Services
from mcp_marketing.services import ops_watch
from mcp_marketing.services.ops_watch import cacheable_tools, collect_warnings
from mcp_marketing.worker.handlers import default_registry
from mcp_marketing.worker.queue import JobQueue
from mcp_marketing.worker.runner import Worker

CLIENT = "00000000-0000-0000-0000-0000000000c1"


class FailingLlm:
    async def list_models(self) -> list[str]:
        raise ConnectionError("gateway mati")


async def _tool_calls(services: Services, tool: str, statuses: list[str]) -> None:
    async with services.db.session() as s:
        for status in statuses:
            s.add(
                ToolCall(
                    request_id="r",
                    tool=tool,
                    args_hash="0" * 64,
                    status=status,
                    duration_ms=5,
                )
            )


async def _failed_jobs(services: Services, kind: str, n: int) -> None:
    queue = JobQueue(services.db)
    for i in range(n):
        await queue.enqueue(kind, {"i": i}, client_id=CLIENT)
    async with services.db.session() as s:
        await s.execute(
            text("UPDATE mcp.jobs SET status = 'failed', finished_at = now() WHERE kind = :k"),
            {"k": kind},
        )


def _events(warnings: list[ops_watch.OpsWarning]) -> list[str]:
    return [w.event for w in warnings]


async def test_quiet_system_has_no_warnings(services: Services) -> None:
    assert await collect_warnings(services) == []


async def test_cache_miss_high_needs_enough_calls(services: Services) -> None:
    tool = cacheable_tools()[0]
    await _tool_calls(services, tool, ["ok"] * (ops_watch.CACHE_MIN_CALLS - 1))
    assert await collect_warnings(services) == []
    await _tool_calls(services, tool, ["ok"])
    [warning] = await collect_warnings(services)
    assert warning.event == "ops.cache_miss_high"
    assert warning.detail == {"tool": tool, "calls": ops_watch.CACHE_MIN_CALLS, "miss_rate": 1.0}


async def test_cache_hits_keep_rate_below_threshold(services: Services) -> None:
    tool = cacheable_tools()[0]
    await _tool_calls(services, tool, ["ok"] * 15 + ["cached"] * 5)
    assert await collect_warnings(services) == []


async def test_job_failing_and_outbox_and_gateway(
    services: Services, monkeypatch: pytest.MonkeyPatch
) -> None:
    await _failed_jobs(services, "web_scrape", ops_watch.JOB_FAIL_WARN)
    monkeypatch.setattr(ops_watch, "OUTBOX_BACKLOG_WARN", -1)
    warnings = await collect_warnings(dataclasses.replace(services, llm=FailingLlm()))
    assert _events(warnings) == ["ops.outbox_backlog", "ops.job_failing", "ops.gateway_degraded"]
    assert warnings[1].detail == {"kind": "web_scrape", "failed_1h": ops_watch.JOB_FAIL_WARN}


async def test_ops_watch_job_reports_warnings(services: Services) -> None:
    await _failed_jobs(services, "web_scrape", ops_watch.JOB_FAIL_WARN)
    reg = default_registry(standalone=True)
    queue = JobQueue(services.db, estimator=reg)
    worker = Worker(services, queue, reg, worker_id="w-ops", use_process_pool=False)
    accepted = await queue.enqueue("ops_watch", {}, client_id=None)
    assert await worker.run_one()
    async with services.db.session() as s:
        job = await s.get(Job, accepted.job_id)
    assert job is not None and job.status == "succeeded"
    assert job.result is not None and job.result["warnings"][0]["event"] == "ops.job_failing"
