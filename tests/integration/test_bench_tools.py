"""Uji performa ringan (TASK-26 §Performa) dengan `scripts/bench_tools.py` terhadap server lokal.

Batas di sini longgar dibanding target NFR-03 supaya tidak flaky di runner CI yang lambat; angka
sebenarnya dicatat di `documentation/eval/performance.md`.
"""

from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path
from types import ModuleType

from mcp_marketing.server.services import Services
from mcp_marketing.services.results.result_store import Owner
from tests.integration.conftest import LiveServer, make_client

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "bench_tools.py"
ROWS = 10_000
# batas CI (target NFR-03: pipeline p95 < 100 ms, data_get p95 < 300 ms)
CI_PIPELINE_P95_MS = 250
CI_DATA_GET_P95_MS = 600


def _bench() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bench_tools", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["bench_tools"] = module
    spec.loader.exec_module(module)
    return module


bench = _bench()


def test_percentile_nearest_rank() -> None:
    assert bench.percentile([], 95) == 0.0
    assert bench.percentile([5.0], 95) == 5.0
    values = [float(i) for i in range(1, 101)]
    assert bench.percentile(values, 50) == 50.0
    assert bench.percentile(values, 95) == 95.0


async def test_twenty_parallel_calls_from_four_clients(
    services: Services, live_server: LiveServer
) -> None:
    keys = [(await make_client(services, name=f"bench{i}"))[0] for i in range(4)]
    result = await bench.run_bench(
        live_server.url + "/mcp",
        keys,
        "toolbox_ping",
        {"message": "bench"},
        calls=80,
        concurrency=20,
    )
    assert result.errors == 0, result.error_samples
    assert len(result.latencies_ms) == 80


async def test_pipeline_overhead_p95(services: Services, live_server: LiveServer) -> None:
    _, identity = await make_client(services, name="overhead")
    durations = []
    for _ in range(100):
        started = time.perf_counter()
        out = await live_server.pipeline.call("toolbox_ping", {"message": "x"}, client=identity)
        durations.append((time.perf_counter() - started) * 1000)
        assert not out.is_error
    assert bench.percentile(durations, 95) < CI_PIPELINE_P95_MS


async def test_data_get_on_ten_thousand_rows_p95(
    services: Services, live_server: LiveServer
) -> None:
    _, identity = await make_client(services, name="bigset")
    rs = await services.results.create(
        kind="bench",
        columns=["id", "name", "score"],
        rows=({"id": i, "name": f"row {i}", "score": i % 97} for i in range(ROWS)),
        owner=Owner(client_id=identity.id),
    )
    args = {
        "handle": rs.handle,
        "filter": {"score": {"op": "gte", "value": 50}},
        "order_by": "-score",
        "limit": 20,
    }
    durations = []
    for _ in range(20):
        started = time.perf_counter()
        out = await live_server.pipeline.call("data_get", args, client=identity)
        durations.append((time.perf_counter() - started) * 1000)
        assert not out.is_error, out.structured
    assert out.structured["total"] > 0
    assert bench.percentile(durations, 95) < CI_DATA_GET_P95_MS
