"""Endpoint admin pemakaian dan debug run (TASK-24). Butuh key `is_admin` (AuthMiddleware).

- `GET /admin/usage?since=YYYY-MM-DD&until=YYYY-MM-DD&group_by=tool|client|day`
- `GET /admin/savings?since&until`: penghematan token per tool terhadap baseline, plus total.
- `GET /admin/runs/{run_id}`: run beserta langkah, tool, dan token per langkah.

Rentang tanggal inklusif, zona `TIMEZONE`, default 30 hari terakhir, maksimal 366 hari.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from mcp_marketing.core.errors import ValidationFailed
from mcp_marketing.models import Run, RunStep
from mcp_marketing.server.services import Services
from mcp_marketing.services.usage_report import GROUP_BY, total_of, usage_between

DEFAULT_RANGE_DAYS = 30
MAX_RANGE_DAYS = 366


def _parse_day(value: str | None, field: str) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationFailed(f"{field} harus berformat YYYY-MM-DD") from exc


def date_range(query: dict[str, str], today: date) -> tuple[date, date]:
    """Kembalikan `[since, until + 1 hari)` dari query string yang sudah divalidasi."""
    until = _parse_day(query.get("until"), "until") or today
    since = _parse_day(query.get("since"), "since") or until - timedelta(
        days=DEFAULT_RANGE_DAYS - 1
    )
    if since > until:
        raise ValidationFailed("since tidak boleh setelah until")
    if (until - since).days >= MAX_RANGE_DAYS:
        raise ValidationFailed(f"rentang maksimal {MAX_RANGE_DAYS} hari")
    return since, until + timedelta(days=1)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _error(err: ValidationFailed) -> JSONResponse:
    return JSONResponse({"error": err.to_structured()}, status_code=422)


def build_usage_routes(services: Services) -> list[Route]:
    def today() -> date:
        return datetime.now(ZoneInfo(services.settings.timezone)).date()

    async def get_usage(request: Request) -> Response:
        group_by = request.query_params.get("group_by", "tool")
        try:
            if group_by not in GROUP_BY:
                raise ValidationFailed(f"group_by harus salah satu dari {', '.join(GROUP_BY)}")
            start, end = date_range(dict(request.query_params), today())
        except ValidationFailed as err:
            return _error(err)
        async with services.db.session() as session:
            rows = await usage_between(session, start, end, group_by=group_by)
        return JSONResponse(
            {
                "since": start.isoformat(),
                "until": (end - timedelta(days=1)).isoformat(),
                "group_by": group_by,
                "rows": [r.as_dict() for r in rows],
                "total": total_of(rows).as_dict(),
            }
        )

    async def get_savings(request: Request) -> Response:
        try:
            start, end = date_range(dict(request.query_params), today())
        except ValidationFailed as err:
            return _error(err)
        async with services.db.session() as session:
            rows = await usage_between(session, start, end, group_by="tool")

        def saving(r: Any) -> dict[str, Any]:
            used = r.output_tokens + r.llm_tokens
            return {
                "tool": r.key,
                "baseline_tokens": r.baseline_tokens,
                "used_tokens": used,
                "saved_tokens": r.baseline_tokens - used if r.baseline_tokens else None,
                "savings_pct": r.savings_pct,
            }

        return JSONResponse(
            {
                "since": start.isoformat(),
                "until": (end - timedelta(days=1)).isoformat(),
                "tools": [saving(r) for r in rows],
                "total": saving(total_of(rows)),
            }
        )

    async def get_run(request: Request) -> Response:
        not_found = JSONResponse({"error": {"code": "NOT_FOUND"}}, status_code=404)
        try:
            run_id = uuid.UUID(request.path_params["run_id"])
        except ValueError:
            return not_found
        async with services.db.session() as session:
            run = await session.get(Run, run_id)
            if run is None:
                return not_found
            steps = (
                await session.scalars(
                    select(RunStep).where(RunStep.run_id == run_id).order_by(RunStep.step)
                )
            ).all()
        return JSONResponse(
            {
                "run": {
                    "run_id": str(run.run_id),
                    "mcp_run_id": run.mcp_run_id,
                    "agent_key": run.agent_key,
                    "trigger": run.trigger,
                    "status": run.status,
                    "tokens_used": run.tokens_used,
                    "token_budget": run.token_budget,
                    "steps": run.steps,
                    "error": run.error,
                    "summary": run.summary,
                    "created_at": _iso(run.created_at),
                    "started_at": _iso(run.started_at),
                    "finished_at": _iso(run.finished_at),
                },
                "steps": [
                    {
                        "step": s.step,
                        "role": s.role,
                        "tool": s.tool,
                        "tokens": s.tokens,
                        "content": s.content,
                        "created_at": _iso(s.created_at),
                    }
                    for s in steps
                ],
            }
        )

    return [
        Route("/admin/usage", get_usage, methods=["GET"]),
        Route("/admin/savings", get_savings, methods=["GET"]),
        Route("/admin/runs/{run_id}", get_run, methods=["GET"]),
    ]
