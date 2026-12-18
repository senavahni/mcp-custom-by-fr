"""TASK-25 §2: handle, job, dan report milik klien atau run lain dijawab `NOT_FOUND`.

Semua panggilan lewat pipeline tool yang sebenarnya. Pesan untuk ID milik orang lain harus sama
dengan pesan untuk ID yang tidak ada, supaya keberadaan ID tidak bisa ditebak.
"""

from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import select

from mcp_marketing.models import Job
from mcp_marketing.models.reports import AnalysisReport
from mcp_marketing.server.auth import ClientIdentity
from mcp_marketing.services.kb.ingest import _report_visible
from mcp_marketing.services.results.result_store import Owner
from mcp_marketing.utils.time import now
from tests.integration.conftest import make_client
from tests.integration.test_kb import Env, _collection, env  # noqa: F401 - fixture

RUN_A = "aaaaaaaa-0000-4000-8000-00000000000a"
RUN_B = "bbbbbbbb-0000-4000-8000-00000000000b"
MISSING_HANDLE = "h_zzzzzzzzzz"
MISSING_JOB = "j_zzzzzzzzzz"


def _agent(name: str) -> ClientIdentity:
    return ClientIdentity(
        id=None, name=f"agent:{name}", kind="agent", toolsets=frozenset({"job", "data", "kb"})
    )


async def _call_as_run(kb_env: Env, run_id: str, tool: str, args: dict[str, Any]) -> Any:
    return await kb_env.pipeline.call(tool, args, client=_agent("t"), run_id=run_id, internal=True)


def _message(outcome: Any) -> str:
    return str(outcome.structured["message"])


async def _stranger(kb_env: Env) -> ClientIdentity:
    _, client = await make_client(
        kb_env.services,
        name="asing",
        toolsets=["kb", "job", "data"],
        workspace_id=kb_env.workspace_id,
    )
    return client


async def test_jobs_of_other_client_or_run_are_not_found(env: Env) -> None:  # noqa: F811
    queue = env.services.jobs
    assert queue is not None
    later = now() + timedelta(hours=1)
    mine = (await queue.enqueue("idle_probe", {}, client_id=env.client.id, run_after=later)).job_id
    run_job = (
        await queue.enqueue("idle_probe", {"r": 1}, client_id=None, run_id=RUN_A, run_after=later)
    ).job_id
    stranger = await _stranger(env)

    missing = await env.call("job_status", {"job_id": MISSING_JOB}, client=stranger)
    for tool, args in (
        ("job_status", {"job_id": mine}),
        ("job_wait", {"job_id": mine, "timeout_s": 0}),
        ("job_cancel", {"job_id": mine}),
    ):
        out = await env.call(tool, args, client=stranger)
        assert out.error_code == "NOT_FOUND", (tool, out.structured)
        assert _message(out) == _message(missing).replace(MISSING_JOB, mine)
    listed = (await env.call("job_list", {}, client=stranger)).structured
    assert mine not in str(listed["items"]["rows"])

    # agent run lain tidak bisa melihat job klien maupun job run lain
    for job_id in (mine, run_job):
        out = await _call_as_run(env, RUN_B, "job_status", {"job_id": job_id})
        assert out.error_code == "NOT_FOUND", out.structured
    cancel = await _call_as_run(env, RUN_B, "job_cancel", {"job_id": run_job})
    assert cancel.error_code == "NOT_FOUND"
    # klien eksternal juga tidak bisa melihat job milik agent run
    assert (await env.call("job_status", {"job_id": run_job})).error_code == "NOT_FOUND"

    async with env.services.db.session() as session:
        result = await session.execute(
            select(Job.id, Job.cancel_requested).where(Job.id.in_((mine, run_job)))
        )
        flags = {job_id: flag for job_id, flag in result.all()}
    assert flags == {mine: False, run_job: False}

    # pemilik sah tetap bisa
    assert (await env.call("job_status", {"job_id": mine})).error_code is None
    assert (await _call_as_run(env, RUN_A, "job_status", {"job_id": run_job})).error_code is None
    for job_id in (mine, run_job):
        await queue.cancel_job(job_id)


async def test_handles_of_other_client_or_run_are_not_found(env: Env) -> None:  # noqa: F811
    rows = [{"author": "a", "likes": 3}, {"author": "b", "likes": 1}]
    client_set = await env.services.results.create(
        kind="k", columns=["author", "likes"], rows=rows, owner=Owner(client_id=env.client.id)
    )
    run_set = await env.services.results.create(
        kind="k", columns=["author", "likes"], rows=rows, owner=Owner(client_id=None, run_id=RUN_A)
    )
    stranger = await _stranger(env)
    missing = await env.call("data_get", {"handle": MISSING_HANDLE}, client=stranger)
    assert missing.error_code == "NOT_FOUND"

    def calls(handle: str) -> list[tuple[str, dict[str, Any]]]:
        return [
            ("data_get", {"handle": handle}),
            ("data_aggregate", {"handle": handle, "group_by": ["author"]}),
            ("data_export", {"handle": handle, "format": "csv"}),
        ]

    for tool, args in calls(client_set.handle):
        out = await env.call(tool, args, client=stranger)
        assert out.error_code == "NOT_FOUND", (tool, out.structured)
        assert _message(out) == _message(missing).replace(MISSING_HANDLE, client_set.handle)
    for handle in (client_set.handle, run_set.handle):
        for tool, args in calls(handle):
            out = await _call_as_run(env, RUN_B, tool, args)
            assert out.error_code == "NOT_FOUND", (tool, handle, out.structured)
    assert (await env.call("data_get", {"handle": run_set.handle})).error_code == "NOT_FOUND"

    # pemilik sah tetap bisa
    assert (await env.call("data_get", {"handle": client_set.handle})).error_code is None
    own = await _call_as_run(env, RUN_A, "data_get", {"handle": run_set.handle})
    assert own.error_code is None and own.structured["total"] == 2


async def test_reports_of_other_client_are_not_found(env: Env) -> None:  # noqa: F811
    cid = await _collection(env, "laporan")
    async with env.services.db.session() as session:
        session.add(
            AnalysisReport(
                id="r_owntest0001",
                kind="market",
                title="Milik klien",
                params={},
                summary="Ringkas.",
                content={"sections": []},
                client_id=uuid.UUID(env.client.id),
            )
        )
    stranger = await _stranger(env)
    stranger_cid = (
        await env.call("kb_collection_create", {"name": "asing"}, client=stranger)
    ).structured["id"]

    def ingest(value: str) -> dict[str, Any]:
        return {
            "collection_id": str(stranger_cid),
            "source": {"type": "report", "value": value},
            "wait_s": 20,
        }

    foreign = await env.call("kb_ingest", ingest("r_owntest0001"), client=stranger)
    absent = await env.call("kb_ingest", ingest("r_tidakada01"), client=stranger)
    assert foreign.error_code == "NOT_FOUND", foreign.structured
    assert absent.error_code == "NOT_FOUND", absent.structured
    assert _message(foreign).replace("r_owntest0001", "X") == _message(absent).replace(
        "r_tidakada01", "X"
    )
    async with env.services.db.session() as session:
        report = await session.get(AnalysisReport, "r_owntest0001")
    assert report is not None
    assert not _report_visible(report, Owner(client_id=None, run_id=RUN_B))

    # pemilik sah tetap bisa
    own = await env.call(
        "kb_ingest",
        {
            "collection_id": cid,
            "source": {"type": "report", "value": "r_owntest0001"},
            "wait_s": 20,
        },
    )
    assert own.error_code is None, own.structured
