"""Pemakaian dari `mcp.usage_daily` (TASK-24): `manage.py usage-report`, `/admin/usage|savings`."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import String, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from mcp_marketing.models import ApiClient
from mcp_marketing.models.usage import UsageDaily

GROUP_BY = ("tool", "client", "day")


@dataclass(frozen=True)
class UsageTotals:
    """Jumlah pemakaian untuk satu kunci grup (nama tool, nama klien, atau tanggal)."""

    key: str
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

    def _rate(self, n: int) -> float:
        return round(n / self.calls, 4) if self.calls else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {
            **asdict(self),
            "cost_usd": float(self.cost_usd),
            "error_rate": self._rate(self.errors),
            "cache_hit_rate": self._rate(self.cache_hits),
            "savings_pct": self.savings_pct,
        }


def month_range(month: str) -> tuple[date, date]:
    """'2026-11' -> (2026-11-01, 2026-12-01)."""
    start = date.fromisoformat(f"{month}-01")
    end = date(start.year + start.month // 12, start.month % 12 + 1, 1)
    return start, end


def total_of(rows: list[UsageTotals], key: str = "Total") -> UsageTotals:
    return UsageTotals(
        key=key,
        calls=sum(u.calls for u in rows),
        errors=sum(u.errors for u in rows),
        cache_hits=sum(u.cache_hits for u in rows),
        output_tokens=sum(u.output_tokens for u in rows),
        baseline_tokens=sum(u.baseline_tokens for u in rows),
        llm_tokens=sum(u.llm_tokens for u in rows),
        cost_usd=sum((u.cost_usd for u in rows), Decimal(0)),
    )


async def usage_between(
    session: AsyncSession, start: date, end: date, *, group_by: str = "tool"
) -> list[UsageTotals]:
    """Agregasi `[start, end)` per `group_by` (`tool`, `client`, atau `day`)."""
    if group_by not in GROUP_BY:
        raise ValueError(f"group_by harus salah satu dari {GROUP_BY}")
    key: Any = {
        "tool": UsageDaily.tool,
        "client": func.coalesce(ApiClient.name, cast(UsageDaily.client_id, String)),
        "day": cast(UsageDaily.day, String),
    }[group_by]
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
        select(key, *(func.coalesce(func.sum(c), 0) for c in columns))
        .select_from(UsageDaily)
        .outerjoin(ApiClient, ApiClient.id == UsageDaily.client_id)
        .where(UsageDaily.day >= start, UsageDaily.day < end)
        .group_by(key)
        .order_by(key)
    )
    rows: list[tuple[Any, ...]] = [tuple(row) for row in (await session.execute(stmt)).all()]
    return [
        UsageTotals(
            key=str(row[0]),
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


async def monthly_usage(session: AsyncSession, month: str) -> list[UsageTotals]:
    start, end = month_range(month)
    return await usage_between(session, start, end, group_by="tool")


def render_markdown(month: str, usage: list[UsageTotals]) -> str:
    lines = [
        f"# Laporan pemakaian MCP — {month}",
        "",
        "| Tool | Panggilan | Error | Cache hit | Token output | Token LLM | Biaya USD | Hemat |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for u in usage:
        saving = "-" if u.savings_pct is None else f"{u.savings_pct}%"
        lines.append(
            f"| {u.key} | {u.calls} | {u.errors} | {u.cache_hits} | {u.output_tokens} "
            f"| {u.llm_tokens} | {u.cost_usd:.4f} | {saving} |"
        )
    total = total_of(usage)
    saving = "-" if total.savings_pct is None else f"{total.savings_pct}%"
    lines.append(
        f"| **Total** | {total.calls} | {total.errors} | {total.cache_hits} "
        f"| {total.output_tokens} | {total.llm_tokens} | {total.cost_usd:.4f} | {saving} |"
    )
    if not usage:
        lines.append("")
        lines.append("Belum ada data pemakaian pada bulan ini.")
    return "\n".join(lines) + "\n"
