"""Kontrak lintas repo: fixture MCP divalidasi Zod Dashboard dan sebaliknya (MIG-01/TASK-26).

Butuh repo `marketingdashboardjtp` bersebelahan dengan build `backend/dist`. Dilewati bila tidak ada.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from mcp_marketing.schemas import intel_v13 as v13

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = ROOT.parent / "marketingdashboardjtp"
BACKEND = DASHBOARD / "backend"
NODE = shutil.which("node") or r"D:\Data.Fahrul\Documents\PortableDev\node\node.exe"
DRIFT_13 = (
    "Kontrak 1.3 MCP dan Dashboard berbeda bentuk (spec/params, estimate, workspace_id event, "
    "llm_assist job_view). Lihat documentation/contract-report.md."
)

pytestmark = pytest.mark.contract

V13_MODELS: dict[str, type[BaseModel]] = {
    "job_create_input": v13.KindJobCreateIn,
    "job_estimate_input": v13.KindJobEstimateIn,
    "estimate": v13.KindEstimate,
    "job_accepted": v13.KindJobAcceptedOut,
    "job_view": v13.KindJobView,
}


def _require_dashboard_build() -> None:
    if not Path(NODE).exists() or not (BACKEND / "dist" / "shared" / "schemas").exists():
        pytest.skip("node atau build dist/ Dashboard tidak tersedia")


def _pydantic_errors(fx: dict[str, Any]) -> list[str]:
    try:
        if fx["schema"] == "event":
            env = v13.EventEnvelope13.model_validate(fx["payload"])
            v13.validate_event_data_v13(env.event_type, env.data)
        else:
            V13_MODELS[fx["schema"]].model_validate(fx["payload"])
    except ValidationError as exc:
        return [".".join(map(str, e["loc"])) for e in exc.errors()] or ["<root>"]
    except ValueError as exc:
        return [str(exc)]
    return []


def test_intel_12_fixtures_identical_to_dashboard() -> None:
    theirs = DASHBOARD / "contracts" / "intel-1.2" / "SHA256SUMS"
    if not theirs.exists():
        pytest.skip("repo Dashboard tidak tersedia")
    ours = ROOT / "contracts" / "intel-1.2" / "SHA256SUMS"
    assert ours.read_bytes() == theirs.read_bytes()


@pytest.mark.xfail(strict=True, reason=DRIFT_13)
def test_v13_mcp_fixtures_match_dashboard_zod() -> None:
    _require_dashboard_build()
    proc = subprocess.run(
        [
            NODE,
            str(ROOT / "tests" / "contract" / "validate_v13_with_zod.cjs"),
            str(BACKEND),
            str(ROOT / "contracts" / "1.3" / "fixtures"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    results = json.loads(proc.stdout)
    mismatches = [r["name"] for r in results if r["supported"] and r["expected"] != r["valid"]]
    assert results and mismatches == []


@pytest.mark.xfail(strict=True, reason=DRIFT_13)
def test_v13_dashboard_fixtures_match_mcp_pydantic() -> None:
    fixtures = DASHBOARD / "contracts" / "1.3" / "fixtures"
    if not fixtures.exists():
        pytest.skip("repo Dashboard tidak tersedia")
    mismatches = []
    for path in sorted(fixtures.glob("*.json")):
        fx = json.loads(path.read_text(encoding="utf-8"))
        if fx["schema"] != "event" and fx["schema"] not in V13_MODELS:
            continue  # schema tool 1.3 yang belum punya model di MCP
        if fx["valid"] != (not _pydantic_errors(fx)):
            mismatches.append(fx["name"])
    assert mismatches == []
