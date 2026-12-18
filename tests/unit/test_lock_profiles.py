"""`scripts/lock_profiles.py`: ACL folder cookie browser hanya untuk user layanan (TASK-25 §1)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "lock_profiles.py"
USER = "S-1-5-21-1-2-3-1001"
OTHER = "S-1-5-21-1-2-3-1002"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("lock_profiles", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["lock_profiles"] = module
    spec.loader.exec_module(module)
    return module


lp = _load()
ALLOWED = {USER, lp.SYSTEM_SID, lp.ADMINS_SID}


def test_inherited_acl_with_other_user_is_unsafe() -> None:
    sddl = f"D:AI(A;OICIID;0x1301bf;;;{OTHER})(A;OICIID;FA;;;SY)(A;OICIID;FA;;;BA)(A;;FA;;;{USER})"
    report = lp.parse_sddl(sddl, ALLOWED)
    assert report.protected is False
    assert report.extra_sids == (OTHER,)
    assert not report.ok


def test_protected_acl_with_only_allowed_principals_is_safe() -> None:
    sddl = f"O:{USER}D:PAI(A;OICI;FA;;;{USER})(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)"
    assert lp.parse_sddl(sddl, ALLOWED).ok


def test_deny_entries_are_not_counted_as_access() -> None:
    sddl = f"D:P(D;OICI;FA;;;{OTHER})(A;OICI;FA;;;{USER})"
    assert lp.parse_sddl(sddl, ALLOWED).ok


@pytest.mark.skipif(sys.platform != "win32", reason="icacls hanya ada di Windows")
def test_apply_locks_real_folder(tmp_path: Path) -> None:
    target = tmp_path / "browser_profiles"
    user = lp.current_user_sid()
    lp.apply(target, user)
    report = lp.check(target, user)
    assert report.ok, report
