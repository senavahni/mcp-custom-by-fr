"""Uji performa ringan tool MCP lewat Streamable HTTP (TASK-26 §Performa).

Memanggil satu tool berulang kali dari beberapa klien sekaligus, lalu mencetak p50/p95/maks
latensi (sisi klien, termasuk HTTP) dan jumlah error. Key klien dibaca dari env
`MCP_BENCH_KEYS` (dipisah koma), bukan dari argumen, supaya tidak tercatat di riwayat shell.

    set MCP_BENCH_KEYS=mcpk_...,mcpk_...
    python scripts/bench_tools.py --url http://127.0.0.1:4100/mcp --tool toolbox_ping ^
        --args "{\"message\": \"bench\"}" --calls 200 --concurrency 20

Target NFR-03: overhead pipeline p95 < 100 ms; `data_get` atas handle 10.000 baris p95 < 300 ms;
20 panggilan paralel dari 4 klien tanpa error. Angka sisi server ada di `/metrics`
(`mcp_tool_duration_seconds`).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

KEYS_ENV = "MCP_BENCH_KEYS"


@dataclass(frozen=True)
class BenchResult:
    tool: str
    calls: int
    errors: int
    latencies_ms: list[float] = field(repr=False)
    error_samples: list[str] = field(default_factory=list, repr=False)

    @property
    def p50(self) -> float:
        return percentile(self.latencies_ms, 50)

    @property
    def p95(self) -> float:
        return percentile(self.latencies_ms, 95)

    @property
    def max(self) -> float:
        return max(self.latencies_ms, default=0.0)

    def as_dict(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "calls": self.calls,
            "errors": self.errors,
            "p50_ms": round(self.p50, 1),
            "p95_ms": round(self.p95, 1),
            "max_ms": round(self.max, 1),
            "error_samples": self.error_samples,
        }


def percentile(values: Sequence[float], pct: float) -> float:
    """Persentil nearest-rank; 0 untuk daftar kosong."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, -(-len(ordered) * pct // 100))  # ceil tanpa float
    return ordered[int(rank) - 1]


@asynccontextmanager
async def _session(url: str, key: str) -> AsyncIterator[Client]:
    http = httpx2.AsyncClient(headers={"Authorization": f"Bearer {key}"}, timeout=60)
    try:
        async with Client(streamable_http_client(url, http_client=http)) as client:  # type: ignore[arg-type]
            yield client
    finally:
        await http.aclose()


async def run_bench(
    url: str,
    keys: Sequence[str],
    tool: str,
    arguments: dict[str, Any],
    *,
    calls: int,
    concurrency: int,
) -> BenchResult:
    """`calls` panggilan dibagi rata ke sesi per key; maksimal `concurrency` berjalan bersamaan."""
    if not keys:
        raise ValueError("butuh minimal satu key klien")
    sem = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    errors: list[str] = []

    async def one(client: Client) -> None:
        async with sem:
            started = time.perf_counter()
            try:
                result = await client.call_tool(tool, arguments)
            except Exception as exc:  # noqa: BLE001 - dihitung sebagai error bench, bukan dilempar
                errors.append(f"{type(exc).__name__}: {exc}"[:200])
                return
            latencies.append((time.perf_counter() - started) * 1000)
            if result.is_error:
                text = result.content[0].text if result.content else "is_error"
                errors.append(str(text)[:200])

    async def per_key(key: str, share: int) -> None:
        async with _session(url, key) as client:
            await asyncio.gather(*(one(client) for _ in range(share)))

    shares = [calls // len(keys) + (1 if i < calls % len(keys) else 0) for i in range(len(keys))]
    await asyncio.gather(*(per_key(k, n) for k, n in zip(keys, shares, strict=True) if n))
    return BenchResult(tool, calls, len(errors), latencies, errors[:5])


def _parse(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--url", default="http://127.0.0.1:4100/mcp")
    p.add_argument("--tool", default="toolbox_ping")
    p.add_argument("--args", default='{"message": "bench"}', help="argumen tool (JSON)")
    p.add_argument("--calls", type=int, default=100)
    p.add_argument("--concurrency", type=int, default=20)
    p.add_argument("--max-p95-ms", type=float, default=None, help="gagal (exit 1) bila p95 lebih")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    keys = [k.strip() for k in os.environ.get(KEYS_ENV, "").split(",") if k.strip()]
    if not keys:
        print(f"Isi {KEYS_ENV} dengan key klien (dipisah koma).", file=sys.stderr)
        return 2
    result = asyncio.run(
        run_bench(
            args.url,
            keys,
            args.tool,
            json.loads(args.args),
            calls=args.calls,
            concurrency=args.concurrency,
        )
    )
    print(json.dumps({**result.as_dict(), "clients": len(keys)}, indent=2))
    too_slow = args.max_p95_ms is not None and result.p95 > args.max_p95_ms
    return 1 if result.errors or too_slow else 0


if __name__ == "__main__":
    raise SystemExit(main())
