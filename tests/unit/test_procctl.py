"""TASK-27: file PID, permintaan stop, dan stopctl dengan proses anak sungguhan."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import ModuleType

import pytest

from mcp_marketing.core import procctl

ROOT = Path(__file__).resolve().parents[2]

# Proses anak: daftar diri, tunggu file stop, lalu keluar rapi (seperti run_worker.py).
CHILD = """
import sys, threading
sys.path.insert(0, {root!r})
from mcp_marketing.core import procctl
procctl.POLL_S = 0.1
entry = procctl.register(__import__("pathlib").Path({run!r}), "worker")
stopped = threading.Event()
if {honor}:
    procctl.watch_stop(entry, stopped.set)
stopped.wait(30)
procctl.unregister(entry)
"""


def _stopctl() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "stopctl_under_test", ROOT / "scripts" / "stopctl.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _spawn(run: Path, *, honor: bool) -> subprocess.Popen[bytes]:
    code = CHILD.format(root=str(ROOT), run=str(run), honor=honor)
    proc = subprocess.Popen([sys.executable, "-c", code])
    deadline = time.monotonic() + 15
    while not list(run.glob(f"worker-{proc.pid}.pid")):
        assert time.monotonic() < deadline, "proses anak tidak menulis file PID"
        time.sleep(0.05)
    return proc


def _dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


def test_register_list_and_unregister(tmp_path: Path) -> None:
    entry = procctl.register(tmp_path, "server", pid=1234)
    assert entry.pid_path.read_text() == "1234"
    assert procctl.list_processes(tmp_path) == [entry]
    procctl.request_stop(entry)
    assert entry.stop_path.exists()
    procctl.unregister(entry)
    assert procctl.list_processes(tmp_path) == [] and not entry.stop_path.exists()


def test_register_clears_old_stop_request(tmp_path: Path) -> None:
    first = procctl.register(tmp_path, "worker", pid=77)
    procctl.request_stop(first)
    procctl.register(tmp_path, "worker", pid=77)
    assert not first.stop_path.exists()


def test_is_alive() -> None:
    assert procctl.is_alive(os.getpid()) is True
    assert procctl.is_alive(_dead_pid()) is False


def test_watch_stop_calls_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(procctl, "POLL_S", 0.05)
    entry = procctl.register(tmp_path, "server", pid=5)
    called = threading.Event()
    procctl.watch_stop(entry, called.set)
    procctl.request_stop(entry)
    assert called.wait(5)


def test_stopctl_graceful_stop_and_stale_cleanup(tmp_path: Path) -> None:
    proc = _spawn(tmp_path, honor=True)
    stale = procctl.register(tmp_path, "server", pid=_dead_pid())
    left = _stopctl().stop(tmp_path, timeout_s=15)
    assert left == [] and proc.wait(10) == 0
    assert procctl.list_processes(tmp_path) == [] and not stale.pid_path.exists()


def test_stopctl_reports_process_that_ignores_stop(tmp_path: Path) -> None:
    proc = _spawn(tmp_path, honor=False)
    try:
        left = _stopctl().stop(tmp_path, timeout_s=0.5)
        assert [e.pid for e in left] == [proc.pid]
    finally:
        proc.kill()
        proc.wait(10)


def test_stopctl_only_filters_by_name(tmp_path: Path) -> None:
    proc = _spawn(tmp_path, honor=True)
    try:
        assert _stopctl().stop(tmp_path, timeout_s=0.2, only="server") == []
        assert proc.poll() is None
    finally:
        proc.kill()
        proc.wait(10)
