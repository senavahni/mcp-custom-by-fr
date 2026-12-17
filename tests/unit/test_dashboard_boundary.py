"""MIG-04: akses langsung ke tabel Dashboard tidak boleh bertambah selama migrasi ke API.

Coret modul dari ALLOWED setelah pembacaannya pindah ke API Dashboard
(documentation/planning/DASHBOARD-READ-API.md).
"""

from __future__ import annotations

import ast
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[2] / "mcp_marketing"
DASHBOARD_MODELS = "mcp_marketing.models.dashboard"
ALLOWED = {
    "services/db/entities.py",
    "services/db/query.py",
    "services/kb/sync.py",
    "tools/kb.py",
    "tools/task.py",
    "tools/tpl.py",
}


def _imports_dashboard_models(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module == DASHBOARD_MODELS:
                return True
            if node.module == "mcp_marketing.models" and any(
                a.name == "dashboard" for a in node.names
            ):
                return True
        if isinstance(node, ast.Import) and any(a.name == DASHBOARD_MODELS for a in node.names):
            return True
    return False


def test_dashboard_table_access_limited_to_known_modules() -> None:
    found = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if path.name != "__init__.py" and path.relative_to(PACKAGE).parts[0] != "models"
        if _imports_dashboard_models(ast.parse(path.read_text(encoding="utf-8")))
    }
    assert found == ALLOWED
