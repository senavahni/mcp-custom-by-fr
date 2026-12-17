"""File PID dan permintaan stop untuk server/worker (TASK-27).

Tiap proses menulis `<run_dir>/<name>-<pid>.pid` saat start dan menghapusnya saat keluar.
`scripts/stopctl.py` meminta proses berhenti dengan membuat `<name>-<pid>.stop`; sebuah thread
di proses itu melihat file tersebut dan memulai shutdown yang sama dengan Ctrl+C. Cara ini dipakai
karena di Windows Ctrl+C tidak bisa dikirim ke proses di jendela konsol lain.
"""

from __future__ import annotations

import os
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

POLL_S = 1.0
_STILL_ACTIVE = 259


@dataclass(frozen=True)
class ProcessFile:
    name: str
    pid: int
    pid_path: Path

    @property
    def stop_path(self) -> Path:
        return self.pid_path.with_suffix(".stop")


def run_dir(storage_dir: Path) -> Path:
    path = storage_dir / "run"
    path.mkdir(parents=True, exist_ok=True)
    return path


def register(directory: Path, name: str, pid: int | None = None) -> ProcessFile:
    pid = os.getpid() if pid is None else pid
    entry = ProcessFile(name, pid, directory / f"{name}-{pid}.pid")
    entry.stop_path.unlink(missing_ok=True)
    entry.pid_path.write_text(str(pid), encoding="ascii")
    return entry


def unregister(entry: ProcessFile) -> None:
    entry.pid_path.unlink(missing_ok=True)
    entry.stop_path.unlink(missing_ok=True)


def list_processes(directory: Path) -> list[ProcessFile]:
    entries = []
    for path in sorted(directory.glob("*.pid")):
        name, _, pid = path.stem.rpartition("-")
        if name and pid.isdigit():
            entries.append(ProcessFile(name, int(pid), path))
    return entries


def request_stop(entry: ProcessFile) -> None:
    entry.stop_path.write_text("stop", encoding="ascii")


def is_alive(pid: int) -> bool:
    """Cek proses tanpa mengirim sinyal (di Windows `os.kill` justru mematikan proses)."""
    if sys.platform != "win32":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        return bool(ok) and code.value == _STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def watch_stop(entry: ProcessFile, on_stop: Callable[[], None]) -> threading.Event:
    """Panggil `on_stop` sekali saat file stop muncul; set event hasilnya untuk berhenti."""
    done = threading.Event()

    def loop() -> None:
        while not done.wait(POLL_S):
            if entry.stop_path.exists():
                on_stop()
                return

    threading.Thread(target=loop, name=f"stop-watch-{entry.name}", daemon=True).start()
    return done
