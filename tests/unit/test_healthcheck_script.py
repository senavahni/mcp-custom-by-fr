"""TASK-27: scripts/healthcheck.py memberi exit code dari /health/ready."""

from __future__ import annotations

import subprocess
import sys
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "healthcheck.py"
RESPONSES = {
    "/ok": (200, b'{"status":"ok","db":true}'),
    "/down": (503, b'{"status":"down","db":false}'),
    "/html": (200, b"<html>bukan json</html>"),
}


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802 - nama dari BaseHTTPRequestHandler
        code, body = RESPONSES[self.path]
        self.send_response(code)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture
def base_url() -> Iterator[str]:
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def _run(url: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--url", url, "--timeout", "2"],
        capture_output=True,
        text=True,
    )


@pytest.mark.parametrize(("path", "code"), [("/ok", 0), ("/down", 1), ("/html", 1)])
def test_exit_code_follows_readiness(base_url: str, path: str, code: int) -> None:
    assert _run(base_url + path).returncode == code


def test_unreachable_server_fails() -> None:
    result = _run("http://127.0.0.1:9/health/ready")
    assert result.returncode == 1
    assert result.stdout.startswith("GAGAL")
