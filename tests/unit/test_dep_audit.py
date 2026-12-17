"""TASK-25: pengecualian audit dependensi wajib ditinjau ulang setelah `review_by`."""

from __future__ import annotations

import importlib.util
import json
from datetime import date
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "dep_audit.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("dep_audit", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_repo_exceptions_are_documented() -> None:
    entries = json.loads(_load().EXCEPTIONS.read_text(encoding="utf-8"))
    for entry in entries:
        assert {"id", "package", "reason", "review_by"} <= entry.keys()
        assert len(entry["reason"]) > 20
        date.fromisoformat(entry["review_by"])


def test_expired_exception_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    module = _load()
    path = tmp_path / "exceptions.json"
    path.write_text(
        json.dumps(
            [
                {"id": "A", "package": "x", "reason": "r", "review_by": "2026-01-01"},
                {"id": "B", "package": "y", "reason": "r", "review_by": "2027-01-01"},
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(module, "EXCEPTIONS", path)
    active, expired = module.load_exceptions(date(2026, 6, 1))
    assert active == ["B"]
    assert expired == ["A (x) lewat review_by 2026-01-01"]
