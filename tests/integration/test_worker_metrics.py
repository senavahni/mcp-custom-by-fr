"""TASK-24: metrik worker mencatat hasil job yang sebenarnya, lama eksekusi, dan isi antrean."""

from __future__ import annotations

from typing import Any

from prometheus_client import REGISTRY

from mcp_marketing.core.errors import ToolError
from mcp_marketing.schemas.common import JobEstimate
from mcp_marketing.server.services import Services
from mcp_marketing.worker.handlers.base import HandlerRegistry, JobCtx, JobResult
from mcp_marketing.worker.queue import JobQueue
from mcp_marketing.worker.runner import Worker

CLIENT = "00000000-0000-0000-0000-0000000000c1"


class Outcome:
    kind = "metric_probe"

    async def estimate(self, params: dict[str, Any]) -> JobEstimate:
        return JobEstimate(seconds=1)

    async def run(self, job: JobCtx) -> JobResult:
        if job.params.get("fail"):
            raise ToolError("gagal permanen", code="JOB_FAILED", retryable=False)
        return JobResult({"summary": "ok"})


def _sample(name: str, labels: dict[str, str]) -> float:
    return REGISTRY.get_sample_value(name, labels) or 0.0


def _worker(services: Services) -> tuple[Worker, JobQueue]:
    reg = HandlerRegistry()
    reg.register(Outcome())
    queue = JobQueue(services.db, estimator=reg)
    worker = Worker(services, queue, reg, worker_id="w-metrics", use_process_pool=False)
    return worker, queue


async def test_jobs_total_uses_real_outcome_and_duration(services: Services) -> None:
    worker, queue = _worker(services)
    ok_before = _sample("mcp_jobs_total", {"kind": "metric_probe", "status": "succeeded"})
    failed_before = _sample("mcp_jobs_total", {"kind": "metric_probe", "status": "failed"})
    count_before = _sample("mcp_job_duration_seconds_count", {"kind": "metric_probe"})
    await queue.enqueue("metric_probe", {"n": 1}, client_id=CLIENT)
    await queue.enqueue("metric_probe", {"fail": True}, client_id=CLIENT)
    assert await worker.run_one() and await worker.run_one()
    labels = {"kind": "metric_probe"}
    assert _sample("mcp_jobs_total", {**labels, "status": "succeeded"}) == ok_before + 1
    assert _sample("mcp_jobs_total", {**labels, "status": "failed"}) == failed_before + 1
    assert _sample("mcp_job_duration_seconds_count", labels) == count_before + 2


async def test_queue_gauge_counts_queued_jobs(services: Services) -> None:
    worker, queue = _worker(services)
    for n in range(3):
        await queue.enqueue("metric_probe", {"n": n}, client_id=CLIENT)
    assert await queue.status_counts() == {("metric_probe", "queued"): 3}
    await worker._refresh_job_gauge()
    assert _sample("mcp_jobs_queued", {"kind": "metric_probe", "status": "queued"}) == 3
    await worker.run_one()
    await worker._refresh_job_gauge()
    assert _sample("mcp_jobs_queued", {"kind": "metric_probe", "status": "queued"}) == 2
