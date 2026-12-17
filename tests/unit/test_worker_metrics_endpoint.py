"""TASK-24: endpoint /metrics worker (scripts/run_worker.py)."""

from __future__ import annotations

import importlib.util
import socket
import urllib.request
from pathlib import Path
from types import ModuleType

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "run_worker.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("run_worker_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_port_zero_disables_endpoint() -> None:
    assert _load().start_metrics_endpoint(0) is False


def test_serves_prometheus_text() -> None:
    port = _free_port()
    assert _load().start_metrics_endpoint(port) is True
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=5) as resp:
        body = resp.read().decode()
    assert "mcp_jobs_total" in body and "mcp_job_duration_seconds" in body


def test_busy_port_does_not_stop_worker() -> None:
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        assert _load().start_metrics_endpoint(busy.getsockname()[1]) is False
