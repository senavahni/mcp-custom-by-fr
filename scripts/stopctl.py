"""Hentikan server/worker dengan rapi lewat file stop (dipakai stop-all.bat dan update.bat).

    python scripts/stopctl.py [--timeout 45] [--only server|worker]

Exit 0 bila semua proses berhenti sendiri dalam batas waktu, 1 bila masih ada yang hidup
(stop-all.bat lalu mematikannya paksa). File PID milik proses yang sudah mati dibersihkan.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mcp_marketing.core import procctl  # noqa: E402
from mcp_marketing.core.config import ConfigError, get_settings  # noqa: E402

DEFAULT_TIMEOUT_S = 45.0  # server graceful 25 s + cadangan; worker grace 20 s
WAIT_STEP_S = 0.5


def _gone(entry: procctl.ProcessFile) -> bool:
    return not entry.pid_path.exists() or not procctl.is_alive(entry.pid)


def stop(
    directory: Path, *, timeout_s: float, only: str | None = None
) -> list[procctl.ProcessFile]:
    """Minta berhenti, tunggu, dan kembalikan proses yang masih hidup setelah `timeout_s`."""
    waiting = []
    for entry in procctl.list_processes(directory):
        if only and entry.name != only:
            continue
        if not procctl.is_alive(entry.pid):
            procctl.unregister(entry)
            print(f"{entry.name} pid {entry.pid}: sudah mati, file PID dibersihkan")
            continue
        procctl.request_stop(entry)
        print(f"{entry.name} pid {entry.pid}: diminta berhenti")
        waiting.append(entry)
    deadline = time.monotonic() + timeout_s
    while waiting and time.monotonic() < deadline:
        time.sleep(WAIT_STEP_S)
        waiting = [e for e in waiting if not _gone(e)]
    for entry in procctl.list_processes(directory):
        if not procctl.is_alive(entry.pid):
            procctl.unregister(entry)
    return waiting


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hentikan server/worker MCP dengan rapi")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S)
    parser.add_argument("--only", choices=["server", "worker"])
    args = parser.parse_args(argv)
    try:
        settings = get_settings()
    except ConfigError as exc:
        print(f"GAGAL: {exc}", file=sys.stderr)
        return 2
    left = stop(procctl.run_dir(settings.storage_dir), timeout_s=args.timeout, only=args.only)
    for entry in left:
        print(f"{entry.name} pid {entry.pid}: belum berhenti setelah {args.timeout:.0f} s")
    return 1 if left else 0


if __name__ == "__main__":
    sys.exit(main())
