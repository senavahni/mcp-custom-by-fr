"""Audit kerentanan dependensi (TASK-25): pip-audit atas requirements.lock.txt.

Gagal bila ada kerentanan di luar security/audit-exceptions.json, atau bila pengecualian sudah
melewati `review_by` (harus ditinjau ulang). Tanpa pip-audit terpasang, langkah ini dilewati
dengan pesan jelas; CI selalu memasangnya.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements.lock.txt"
EXCEPTIONS = ROOT / "security" / "audit-exceptions.json"


def load_exceptions(today: date) -> tuple[list[str], list[str]]:
    """Kembalikan (id yang boleh diabaikan, pesan pengecualian kedaluwarsa)."""
    entries = json.loads(EXCEPTIONS.read_text(encoding="utf-8"))
    active, expired = [], []
    for entry in entries:
        if date.fromisoformat(entry["review_by"]) < today:
            expired.append(
                f"{entry['id']} ({entry['package']}) lewat review_by {entry['review_by']}"
            )
        else:
            active.append(entry["id"])
    return active, expired


def main() -> int:
    if importlib.util.find_spec("pip_audit") is None:
        print("dep audit: DILEWATI, pip-audit belum terpasang. CI tetap menjalankannya.")
        return 0
    ignored, expired = load_exceptions(date.today())
    if expired:
        print("dep audit: pengecualian harus ditinjau ulang:\n  " + "\n  ".join(expired))
        return 1
    cmd = [
        sys.executable,
        "-m",
        "pip_audit",
        "-r",
        str(LOCK),
        "--no-deps",
        "--disable-pip",
        "--progress-spinner",
        "off",
    ]
    for vuln_id in ignored:
        cmd += ["--ignore-vuln", vuln_id]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    print(proc.stdout.strip() or "dep audit: tidak ada kerentanan di luar pengecualian")
    if proc.returncode != 0:
        print(proc.stderr.strip()[-2000:], file=sys.stderr)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
