"""TASK-24: output tool yang dipotong keras menulis warning `tool.output_hard_truncated`."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from mcp_marketing.core.config import get_settings
from mcp_marketing.server import pipeline as pipeline_mod
from mcp_marketing.server.pipeline import ToolPipeline
from mcp_marketing.server.registry import get_tool
from mcp_marketing.tools import load_all


class RecordingLog:
    """Pengganti logger modul; capture_logs structlog tidak andal bila logger sudah di-cache."""

    def __init__(self) -> None:
        self.warnings: list[tuple[str, dict[str, Any]]] = []

    def warning(self, event: str, **kw: Any) -> None:
        self.warnings.append((event, kw))

    def __getattr__(self, _name: str) -> Any:
        return lambda *a, **k: None


@pytest.fixture
def log(monkeypatch: pytest.MonkeyPatch) -> RecordingLog:
    recorder = RecordingLog()
    monkeypatch.setattr(pipeline_mod, "log", recorder)
    return recorder


def _finish(out: dict[str, Any], response_format: str) -> Any:
    load_all()
    spec = get_tool("job_list")
    assert spec is not None and not spec.machine_output
    services: Any = SimpleNamespace(settings=get_settings())
    ctx: Any = SimpleNamespace(llm_tokens=0, external_units=0, baseline_tokens=None)
    return ToolPipeline(services)._finish(spec, out, response_format, ctx, status="ok")


def test_hard_truncation_logs_warning(log: RecordingLog) -> None:
    huge = {"summary": "banyak", "items": [{"text": "x" * 400} for _ in range(400)]}
    outcome = _finish(huge, "detailed")
    assert outcome.structured["truncated"] is True
    [(event, detail)] = log.warnings
    assert event == "tool.output_hard_truncated" and detail["tool"] == "job_list"
    assert detail["tokens_before"] > detail["tokens_after"]


def test_small_output_logs_nothing(log: RecordingLog) -> None:
    _finish({"summary": "kecil"}, "concise")
    assert log.warnings == []
