from datetime import date
from decimal import Decimal

import pytest

from mcp_marketing.services.usage_report import UsageTotals, month_range, render_markdown


def _usage(tool: str, *, baseline: int, output: int, llm: int = 0) -> UsageTotals:
    return UsageTotals(tool, 10, 1, 4, output, baseline, llm, Decimal("0.25"))


@pytest.mark.parametrize(
    ("month", "expected"),
    [
        ("2026-11", (date(2026, 11, 1), date(2026, 12, 1))),
        ("2026-12", (date(2026, 12, 1), date(2027, 1, 1))),
    ],
)
def test_month_range_handles_year_end(month: str, expected: tuple[date, date]) -> None:
    assert month_range(month) == expected


def test_savings_relative_to_baseline() -> None:
    assert _usage("a", baseline=1000, output=150, llm=50).savings_pct == 80.0
    assert _usage("b", baseline=0, output=150).savings_pct is None


def test_markdown_lists_tools_and_total() -> None:
    report = render_markdown(
        "2026-11",
        [_usage("data_get", baseline=1000, output=200), _usage("kb_search", baseline=0, output=50)],
    )
    assert "| data_get | 10 | 1 | 4 | 200 | 0 | 0.2500 | 80.0% |" in report
    assert "| kb_search | 10 | 1 | 4 | 50 | 0 | 0.2500 | - |" in report
    assert "| **Total** | 20 | 2 | 8 | 250 | 0 | 0.5000 | 75.0% |" in report


def test_markdown_empty_month() -> None:
    report = render_markdown("2026-01", [])
    assert "| **Total** | 0 | 0 | 0 | 0 | 0 | 0.0000 | - |" in report
    assert "Belum ada data" in report
