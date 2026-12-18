"""Kunci ACL folder `browser_profiles/` (berisi cookie login) untuk user layanan saja (TASK-25 §1).

Windows saja. `--check` (default) melaporkan pemberi akses selain user ini, SYSTEM, dan
Administrators, serta apakah pewarisan ACL masih aktif; exit 1 bila tidak aman. `--apply`
memutus pewarisan dan hanya memberi Full Control ke ketiga pihak itu (`icacls`).

    python scripts/lock_profiles.py             # cek BROWSER_PROFILES_DIR
    python scripts/lock_profiles.py --apply     # kunci
    python scripts/lock_profiles.py --path D:\\lain\\profiles --apply
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

SYSTEM_SID = "S-1-5-18"
ADMINS_SID = "S-1-5-32-544"
# alias SDDL yang dipakai icacls /save untuk SID terkenal
SDDL_ALIASES = {"SY": SYSTEM_SID, "BA": ADMINS_SID}
_ACE_RE = re.compile(r"\(([AD]);[^;]*;[^;]*;[^;]*;[^;]*;([^)]+)\)")
_DACL_RE = re.compile(r"D:([A-Z]*)")


@dataclass(frozen=True)
class AclReport:
    protected: bool  # pewarisan diputus (SDDL "D:P...")
    extra_sids: tuple[str, ...]  # pemberi akses di luar user/SYSTEM/Administrators

    @property
    def ok(self) -> bool:
        return self.protected and not self.extra_sids


def current_user_sid() -> str:
    out = subprocess.run(
        ["whoami", "/user", "/fo", "csv", "/nh"], capture_output=True, text=True, check=True
    ).stdout
    return out.strip().split(",")[-1].strip('"')


def parse_sddl(sddl: str, allowed: set[str]) -> AclReport:
    """Baca DACL dari SDDL: apakah terlindung dari pewarisan, dan SID allow di luar `allowed`."""
    dacl = sddl[sddl.find("D:") :] if "D:" in sddl else ""
    flags = _DACL_RE.match(dacl)
    protected = bool(flags and "P" in flags.group(1))
    extra = []
    for kind, sid in _ACE_RE.findall(dacl):
        sid = SDDL_ALIASES.get(sid, sid)
        if kind == "A" and sid not in allowed and sid not in extra:
            extra.append(sid)
    return AclReport(protected, tuple(extra))


def read_sddl(path: Path) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "acl.sddl"
        subprocess.run(["icacls", str(path), "/save", str(out)], capture_output=True, check=True)
        return out.read_bytes().decode("utf-16-le").lstrip("\ufeff")


def check(path: Path, user_sid: str) -> AclReport:
    return parse_sddl(read_sddl(path), {user_sid, SYSTEM_SID, ADMINS_SID})


def apply(path: Path, user_sid: str) -> None:
    path.mkdir(parents=True, exist_ok=True)
    grants = [f"*{sid}:(OI)(CI)F" for sid in (user_sid, SYSTEM_SID, ADMINS_SID)]
    subprocess.run(
        ["icacls", str(path), "/inheritance:r", "/grant:r", *grants],
        capture_output=True,
        check=True,
    )


def _default_path() -> Path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from mcp_marketing.core.config import get_settings

    return get_settings().browser.browser_profiles_dir


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--path", type=Path, default=None, help="default: BROWSER_PROFILES_DIR")
    p.add_argument("--apply", action="store_true", help="putus pewarisan dan kunci ACL")
    args = p.parse_args(argv)
    if sys.platform != "win32":
        print("lock_profiles: hanya untuk Windows; di Linux pakai chmod 700.", file=sys.stderr)
        return 2
    path = args.path or _default_path()
    user_sid = current_user_sid()
    if args.apply:
        apply(path, user_sid)
    report = check(path, user_sid)
    print(f"{path}: pewarisan {'diputus' if report.protected else 'MASIH AKTIF'}")
    for sid in report.extra_sids:
        print(f"  akses tambahan: {sid}")
    print("ACL aman" if report.ok else "ACL TIDAK AMAN: jalankan dengan --apply")
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
