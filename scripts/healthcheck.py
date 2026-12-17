"""Cek kesiapan MCP untuk monitor dan Task Scheduler: exit 0 bila /health/ready sehat, 1 bila tidak.

    python scripts/healthcheck.py [--url http://127.0.0.1:4100/health/ready] [--timeout 5]

Tanpa --url, port diambil dari APP_PORT (default 4100). Hanya memakai pustaka standar.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_PORT = "4100"


def check(url: str, timeout: float) -> tuple[bool, str]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 - URL operator
            body = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:300]}"
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return False, f"tidak terjangkau: {exc}"
    try:
        healthy = status == 200 and json.loads(body).get("status") == "ok"
    except ValueError:
        return False, f"respons bukan JSON: {body[:300]}"
    return healthy, body[:300]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cek /health/ready MCP")
    port = os.environ.get("APP_PORT", DEFAULT_PORT)
    parser.add_argument("--url", default=f"http://127.0.0.1:{port}/health/ready")
    parser.add_argument("--timeout", type=float, default=5.0)
    args = parser.parse_args(argv)
    healthy, detail = check(args.url, args.timeout)
    print(("OK " if healthy else "GAGAL ") + detail)
    return 0 if healthy else 1


if __name__ == "__main__":
    sys.exit(main())
