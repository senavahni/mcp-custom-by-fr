"""Pseudonim handle sosmed untuk `SOCIAL_PRIVACY_MODE=strict` (TASK-25)."""

from __future__ import annotations

import re
from typing import Any

from mcp_marketing.utils.crypto import hmac_sha256_hex


def pseudonym(handle: str, key: str) -> str:
    """Pengganti handle yang stabil per instalasi: `u_` + 12 hex HMAC; handle asli tetap di DB."""
    normalized = handle.strip().lstrip("@").lower()
    return "u_" + hmac_sha256_hex("social-handle|" + key, normalized)[:12]


def pseudonymize_authors(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    """SOCIAL_PRIVACY_MODE=strict: ganti `author` (dan handle di `url`) dengan pseudonim."""
    out = []
    for row in rows:
        handle = row.get("author")
        if not handle:
            out.append(row)
            continue
        alias = pseudonym(handle, key)
        url = row.get("url")
        if isinstance(url, str):
            bare = re.escape(handle.lstrip("@"))
            url = re.sub(rf"/@?{bare}(?=/|$|\?)", f"/{alias}", url, flags=re.IGNORECASE)
        out.append({**row, "author": alias, "url": url})
    return out
