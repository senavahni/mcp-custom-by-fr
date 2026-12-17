"""Latihan pemindahan skema mcp ke database lain (MIG-04): dump -> restore -> rekonsiliasi.

Hentikan server dan worker sebelum menjalankan. Koneksi superuser memakai variabel PG* standar
(PGHOST, PGPORT, PGUSER, PGPASSWORD). Password role untuk bootstrap target dibaca dari
MCP_OWNER_PW dan MCP_APP_PW, sama dengan instalasi asal.

    python scripts/drill_restore.py --source marketing_dashboard --target mcp_new [--standalone]

Keluar 0 bila semua tabel cocok, 1 bila ada selisih.
Prosedur lengkap: documentation/planning/MIG-04-DRILL.md
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PG_BIN = Path(r"D:\Data.Fahrul\Documents\PortableDev\postgres\pgsql\bin")

CHECKSUM_SQL = r"""
SELECT format(
  'SELECT %L, count(*), '
  || 'md5(coalesce(string_agg(t::text, '','' ORDER BY t::text), '''')) FROM mcp.%I t',
  tablename, tablename)
FROM pg_tables WHERE schemaname = 'mcp' ORDER BY tablename \gexec
"""
STATUS_SQL = """
SELECT 'jobs:' || status || '=' || count(*) FROM mcp.jobs GROUP BY status
UNION ALL
SELECT 'outbox:' || status || '=' || count(*) FROM mcp.webhook_outbox GROUP BY status
ORDER BY 1
"""


def pg_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    bin_dir = Path(os.environ.get("PG_BIN", DEFAULT_PG_BIN))
    return str(bin_dir / f"{name}.exe")


def run(*args: str, stdin: str | None = None) -> str:
    proc = subprocess.run(args, input=stdin, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"{Path(args[0]).name} gagal: {proc.stderr.strip()}")
    return proc.stdout


def psql(db: str, *args: str, stdin: str | None = None) -> str:
    return run(pg_tool("psql"), "-X", "-v", "ON_ERROR_STOP=1", "-d", db, *args, stdin=stdin)


def checksums(db: str) -> dict[str, str]:
    out = psql(db, "-Atq", "-F", "|", stdin=CHECKSUM_SQL)
    return dict(line.split("|", 1) for line in out.splitlines() if line)


def prepare_target(target: str, standalone: bool) -> None:
    owner_pw, app_pw = os.environ.get("MCP_OWNER_PW"), os.environ.get("MCP_APP_PW")
    if not owner_pw or not app_pw:
        raise SystemExit("MCP_OWNER_PW dan MCP_APP_PW wajib diisi (sama dengan instalasi asal)")
    run(pg_tool("createdb"), target)
    psql(
        target,
        "-q",
        "-v",
        f"standalone={'true' if standalone else 'false'}",
        "-v",
        f"owner_pw={owner_pw}",
        "-v",
        f"app_pw={app_pw}",
        "-f",
        str(ROOT / "scripts" / "sql" / "bootstrap.sql"),
    )
    # bootstrap membuat skema kosong; dump membawa skema lengkap beserta pemilik dan ACL
    psql(target, "-q", "-c", "DROP SCHEMA mcp CASCADE")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, help="database asal")
    parser.add_argument("--target", required=True, help="database tujuan (belum ada)")
    parser.add_argument("--standalone", action="store_true", help="target tanpa skema Dashboard")
    parser.add_argument("--dump", type=Path, help="lokasi file dump (default: folder sementara)")
    args = parser.parse_args()

    dump = args.dump or Path(tempfile.mkdtemp(prefix="mcp-drill-")) / "mcp.dump"
    run(pg_tool("pg_dump"), "-Fc", "-n", "mcp", "-d", args.source, "-f", str(dump))
    print(f"dump: {dump} ({dump.stat().st_size} byte)")
    prepare_target(args.target, args.standalone)
    run(pg_tool("pg_restore"), "--exit-on-error", "-d", args.target, str(dump))

    src, dst = checksums(args.source), checksums(args.target)
    mismatch = sorted(t for t in set(src) | set(dst) if src.get(t) != dst.get(t))
    rows = sum(int(v.split("|")[0]) for v in src.values())
    print(f"tabel: {len(src)}, baris: {rows}, selisih: {', '.join(mismatch) or 'tidak ada'}")
    print("status asal :", " ".join(psql(args.source, "-Atq", "-c", STATUS_SQL).split()) or "-")
    print("status target:", " ".join(psql(args.target, "-Atq", "-c", STATUS_SQL).split()) or "-")
    return 1 if mismatch else 0


if __name__ == "__main__":
    sys.exit(main())
