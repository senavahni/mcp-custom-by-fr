"""Laporan pemakaian bulanan dari `mcp.usage_daily` (TASK-24, `manage.py usage-report`)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from mcp_marketing.models.usage import UsageDaily


@dataclass(frozen=True)
class ToolUsage:
    tool: str
    calls: int
    errors: int
    cache_hits: int
    output_tokens: int
    baseline_tokens: int
    llm_tokens: int
    cost_usd: Decimal

    @property
    def savings_pct(self) -> float | None:
        """Penghematan token terhadap baseline tool naif; None bila baseline tidak dicatat."""
        if self.baseline_tokens <= 0:
            return None
        used = self.output_tokens + self.llm_tokens
        return round(100 * (1 - used / self.baseline_tokens), 1)


def month_range(month: str) -> tuple[date, date]:
    """'2026-11' -> (2026-11-01, 2026-12-01)."""
    start = date.fromisoformat(f"{month}-01")
    end = date(start.year + start.month // 12, start.month % 12 + 1, 1)
    return start, end


async def monthly_usage(session: AsyncSession, month: str) -> list[ToolUsage]:
    start, end = month_range(month)
    columns = (
        UsageDaily.calls,
        UsageDaily.errors,
        UsageDaily.cache_hits,
        UsageDaily.output_tokens,
        UsageDaily.baseline_tokens,
        UsageDaily.llm_tokens,
        UsageDaily.cost_usd,
    )
    stmt = (
        select(UsageDaily.tool, *(func.coalesce(func.sum(c), 0) for c in columns))
        .where(UsageDaily.day >= start, UsageDaily.day < end)
        .group_by(UsageDaily.tool)
        .order_by(UsageDaily.tool)
    )
    rows: list[tuple[Any, ...]] = [tuple(row) for row in (await session.execute(stmt)).all()]
    return [
        ToolUsage(
            tool=str(row[0]),
            calls=int(row[1]),
            errors=int(row[2]),
            cache_hits=int(row[3]),
            output_tokens=int(row[4]),
            baseline_tokens=int(row[5]),
            llm_tokens=int(row[6]),
            cost_usd=Decimal(str(row[7])),
        )
        for row in rows
    ]


def render_markdown(month: str, usage: list[ToolUsage]) -> str:
    lines = [
        f"# Laporan pemakaian MCP — {month}",
        "",
        "| Tool | Panggilan | Error | Cache hit | Token output | Token LLM | Biaya USD | Hemat |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for u in usage:
        saving = "-" if u.savings_pct is None else f"{u.savings_pct}%"
        lines.append(
            f"| {u.tool} | {u.calls} | {u.errors} | {u.cache_hits} | {u.output_tokens} "
            f"| {u.llm_tokens} | {u.cost_usd:.4f} | {saving} |"
        )
    total = ToolUsage(
        tool="Total",
        calls=sum(u.calls for u in usage),
        errors=sum(u.errors for u in usage),
        cache_hits=sum(u.cache_hits for u in usage),
        output_tokens=sum(u.output_tokens for u in usage),
        baseline_tokens=sum(u.baseline_tokens for u in usage),
        llm_tokens=sum(u.llm_tokens for u in usage),
        cost_usd=sum((u.cost_usd for u in usage), Decimal(0)),
    )
    saving = "-" if total.savings_pct is None else f"{total.savings_pct}%"
    lines.append(
        f"| **Total** | {total.calls} | {total.errors} | {total.cache_hits} "
        f"| {total.output_tokens} | {total.llm_tokens} | {total.cost_usd:.4f} | {saving} |"
    )
    if not usage:
        lines.append("")
        lines.append("Belum ada data pemakaian pada bulan ini.")
    return "\n".join(lines) + "\n"
