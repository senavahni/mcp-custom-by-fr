"""TASK-24: output tool yang dipotong keras menulis warning `tool.output_hard_truncated`."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from structlog.testing import capture_logs

from mcp_marketing.core.config import get_settings
from mcp_marketing.server.pipeline import ToolPipeline
from mcp_marketing.server.registry import get_tool
from mcp_marketing.tools import load_all


def _pipeline() -> ToolPipeline:
    services: Any = SimpleNamespace(settings=get_settings())
    return ToolPipeline(services)


def _ctx() -> Any:
    return SimpleNamespace(llm_tokens=0, external_units=0, baseline_tokens=None)


def _spec() -> Any:
    load_all()
    spec = get_tool("job_list")
    assert spec is not None and not spec.machine_output
    return spec


def test_hard_truncation_logs_warning() -> None:
    huge = {"summary": "banyak", "items": [{"text": "x" * 400} for _ in range(400)]}
    with capture_logs() as logs:
        outcome = _pipeline()._finish(_spec(), huge, "detailed", _ctx(), status="ok")
    assert outcome.structured["truncated"] is True
    [event] = [e for e in logs if e["event"] == "tool.output_hard_truncated"]
    assert event["log_level"] == "warning" and event["tool"] == "job_list"
    assert event["tokens_before"] > event["tokens_after"]


def test_small_output_logs_nothing() -> None:
    with capture_logs() as logs:
        _pipeline()._finish(_spec(), {"summary": "kecil"}, "concise", _ctx(), status="ok")
    assert not [e for e in logs if e["event"] == "tool.output_hard_truncated"]
