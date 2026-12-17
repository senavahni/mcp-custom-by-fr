"""TASK-24: gauge `mcp_runs_active` mengikuti jumlah run yang berjalan di proses ini."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

from prometheus_client import REGISTRY

from mcp_marketing.services.agent.runtime import AgentRuntime


async def test_runs_active_follows_running_tasks() -> None:
    services: Any = SimpleNamespace(db=None, llm=None)
    runtime = AgentRuntime(services, pipeline=None, llm=object())  # type: ignore[arg-type]
    assert REGISTRY.get_sample_value("mcp_runs_active") == 0
    blocker = asyncio.Event()
    task = asyncio.create_task(blocker.wait())
    runtime._tasks["run-1"] = task  # noqa: SLF001 - set langsung tanpa DB
    assert REGISTRY.get_sample_value("mcp_runs_active") == 1
    blocker.set()
    await task
    runtime._tasks.clear()  # noqa: SLF001
    assert REGISTRY.get_sample_value("mcp_runs_active") == 0
