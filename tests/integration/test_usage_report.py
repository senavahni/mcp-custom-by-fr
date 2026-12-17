"""TASK-24: agregasi `usage_daily` per bulan untuk `manage.py usage-report`."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from mcp_marketing.core.database import Database
from mcp_marketing.models.usage import UsageDaily
from mcp_marketing.services.usage_report import monthly_usage


async def test_monthly_usage_sums_clients_and_excludes_other_months(clean_db: Database) -> None:
    a, b = uuid.uuid4(), uuid.uuid4()
    async with clean_db.session() as session:
        session.add_all(
            [
                UsageDaily(
                    day=date(2026, 11, 1),
                    client_id=a,
                    tool="data_get",
                    calls=3,
                    output_tokens=100,
                    baseline_tokens=400,
                    cost_usd=Decimal("0.1"),
                ),
                UsageDaily(
                    day=date(2026, 11, 30),
                    client_id=b,
                    tool="data_get",
                    calls=2,
                    output_tokens=50,
                    baseline_tokens=200,
                    cost_usd=Decimal("0.2"),
                ),
                UsageDaily(day=date(2026, 12, 1), client_id=a, tool="data_get", calls=99),
                UsageDaily(day=date(2026, 11, 5), client_id=a, tool="kb_search", calls=1),
            ]
        )
    async with clean_db.session() as session:
        usage = await monthly_usage(session, "2026-11")
    by_tool = {u.tool: u for u in usage}
    assert set(by_tool) == {"data_get", "kb_search"}
    assert by_tool["data_get"].calls == 5
    assert by_tool["data_get"].baseline_tokens == 600
    assert by_tool["data_get"].cost_usd == Decimal("0.3")
    assert by_tool["data_get"].savings_pct == 75.0
