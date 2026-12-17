"""TASK-24: `/admin/usage`, `/admin/savings`, dan `/admin/runs/{id}`."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

import httpx
import pytest

from mcp_marketing.core.errors import ValidationFailed
from mcp_marketing.models import RunStep
from mcp_marketing.models.usage import UsageDaily
from mcp_marketing.server.admin_usage import date_range
from mcp_marketing.server.services import Services
from tests.integration.conftest import LiveServer, make_client
from tests.integration.helpers import make_run


async def _usage_rows(services: Services, client_id: uuid.UUID) -> None:
    async with services.db.session() as s:
        s.add_all(
            [
                UsageDaily(
                    day=date(2026, 11, 2),
                    client_id=client_id,
                    tool="data_get",
                    calls=4,
                    errors=1,
                    cache_hits=2,
                    output_tokens=100,
                    baseline_tokens=1000,
                    llm_tokens=100,
                    cost_usd=Decimal("0.5"),
                ),
                UsageDaily(
                    day=date(2026, 11, 3),
                    client_id=client_id,
                    tool="kb_search",
                    calls=1,
                    output_tokens=50,
                ),
                UsageDaily(day=date(2026, 12, 1), client_id=client_id, tool="data_get", calls=9),
            ]
        )


async def _admin(services: Services) -> tuple[dict[str, str], uuid.UUID]:
    key, identity = await make_client(
        services, name="ops-admin", toolsets=["toolbox"], is_admin=True
    )
    return {"Authorization": f"Bearer {key}"}, uuid.UUID(str(identity.id))


async def test_usage_by_tool_client_and_day(services: Services, live_server: LiveServer) -> None:
    headers, client_id = await _admin(services)
    await _usage_rows(services, client_id)
    period = {"since": "2026-11-01", "until": "2026-11-30"}
    async with httpx.AsyncClient(base_url=live_server.url, headers=headers) as http:
        by_tool = (await http.get("/admin/usage", params=period)).json()
        by_client = (await http.get("/admin/usage", params={**period, "group_by": "client"})).json()
        by_day = (await http.get("/admin/usage", params={**period, "group_by": "day"})).json()
    rows = {r["key"]: r for r in by_tool["rows"]}
    assert set(rows) == {"data_get", "kb_search"}
    assert rows["data_get"]["error_rate"] == 0.25 and rows["data_get"]["cache_hit_rate"] == 0.5
    assert rows["data_get"]["savings_pct"] == 80.0 and rows["data_get"]["cost_usd"] == 0.5
    assert by_tool["total"]["calls"] == 5
    assert [r["key"] for r in by_client["rows"]] == ["ops-admin"]
    assert [r["key"] for r in by_day["rows"]] == ["2026-11-02", "2026-11-03"]


async def test_savings_per_tool_and_total(services: Services, live_server: LiveServer) -> None:
    headers, client_id = await _admin(services)
    await _usage_rows(services, client_id)
    async with httpx.AsyncClient(base_url=live_server.url, headers=headers) as http:
        body = (
            await http.get("/admin/savings", params={"since": "2026-11-01", "until": "2026-11-30"})
        ).json()
    tools = {t["tool"]: t for t in body["tools"]}
    assert tools["data_get"] == {
        "tool": "data_get",
        "baseline_tokens": 1000,
        "used_tokens": 200,
        "saved_tokens": 800,
        "savings_pct": 80.0,
    }
    assert tools["kb_search"]["savings_pct"] is None and tools["kb_search"]["saved_tokens"] is None
    assert body["total"]["used_tokens"] == 250 and body["total"]["savings_pct"] == 75.0


async def test_run_detail_lists_steps(services: Services, live_server: LiveServer) -> None:
    headers, _ = await _admin(services)
    run_id = await make_run(services, tokens_used=120, steps=2)
    async with services.db.session() as s:
        s.add_all(
            [
                RunStep(
                    run_id=uuid.UUID(run_id),
                    step=1,
                    role="assistant",
                    content={"t": "a"},
                    tokens=80,
                ),
                RunStep(
                    run_id=uuid.UUID(run_id),
                    step=2,
                    role="tool",
                    tool="kb_search",
                    content={},
                    tokens=40,
                ),
            ]
        )
    async with httpx.AsyncClient(base_url=live_server.url, headers=headers) as http:
        body = (await http.get(f"/admin/runs/{run_id}")).json()
        missing = await http.get(f"/admin/runs/{uuid.uuid4()}")
        invalid = await http.get("/admin/runs/bukan-uuid")
    assert body["run"]["tokens_used"] == 120 and body["run"]["agent_key"] == "strategist"
    assert [(s["step"], s["tool"], s["tokens"]) for s in body["steps"]] == [
        (1, None, 80),
        (2, "kb_search", 40),
    ]
    assert missing.status_code == 404 and invalid.status_code == 404


async def test_requires_admin_and_validates_query(
    services: Services, live_server: LiveServer
) -> None:
    key, _ = await make_client(services, name="plain", toolsets=["toolbox"])
    headers, _ = await _admin(services)
    async with httpx.AsyncClient(base_url=live_server.url) as http:
        plain = await http.get("/admin/usage", headers={"Authorization": f"Bearer {key}"})
        bad_group = await http.get("/admin/usage", params={"group_by": "x"}, headers=headers)
        bad_date = await http.get("/admin/savings", params={"since": "kemarin"}, headers=headers)
    assert plain.status_code == 403
    assert bad_group.status_code == 422 and bad_date.status_code == 422


def test_date_range_defaults_and_limits() -> None:
    today = date(2026, 12, 17)
    assert date_range({}, today) == (date(2026, 11, 18), date(2026, 12, 18))
    with pytest.raises(ValidationFailed):
        date_range({"since": "2026-12-18", "until": "2026-12-17"}, today)
    with pytest.raises(ValidationFailed):
        date_range({"since": "2025-01-01", "until": "2026-12-17"}, today)
