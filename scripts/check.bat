@echo off
rem Gerbang kualitas: lint, format, tipe, unit test, secret scan, audit dependensi. Berhenti di langkah pertama yang gagal.
rem Test integrasi (PostgreSQL) dijalankan terpisah: scripts\test.bat -m integration
call "%~dp0env.bat"

echo [1/6] ruff check
"%PY%" -m ruff check . || exit /b 1
echo [2/6] ruff format --check
"%PY%" -m ruff format --check . || exit /b 1
echo [3/6] mypy mcp_marketing
"%PY%" -m mypy mcp_marketing || exit /b 1
echo [4/6] pytest (unit)
"%PY%" -m pytest -q -m "not integration and not browser and not live and not contract and not eval" || exit /b 1
echo [5/6] secret scan (repo + logs)
"%PY%" scripts\secret_scan.py || exit /b 1
echo [6/6] audit dependensi (pip-audit)
"%PY%" scripts\dep_audit.py || exit /b 1

echo CHECK OK
