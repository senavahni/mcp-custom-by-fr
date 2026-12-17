"""TASK-25: SOCIAL_PRIVACY_MODE=strict menyamarkan handle penulis di hasil tool dan tool db_*."""

from __future__ import annotations

from mcp_marketing.services.db import entities as reg
from mcp_marketing.utils.privacy import pseudonym, pseudonymize_authors

KEY = "pepper-test"


def test_pseudonym_is_stable_and_case_insensitive() -> None:
    alias = pseudonym("@Budi_Kopi", KEY)
    assert alias == pseudonym("budi_kopi", KEY)
    assert alias.startswith("u_") and len(alias) == 14
    assert pseudonym("budi_kopi", "kunci-lain") != alias


def test_rows_hide_author_and_handle_in_url() -> None:
    rows = [
        {"author": "BudiKopi", "url": "https://x.com/BudiKopi/status/1", "likes": 3},
        {"author": "ani", "url": "https://www.threads.net/@ani/post/AbC", "likes": 1},
        {"author": None, "url": "https://x.com/i/status/2", "likes": 0},
    ]
    out = pseudonymize_authors(rows, KEY)
    budi, ani = pseudonym("BudiKopi", KEY), pseudonym("ani", KEY)
    assert out[0] == {"author": budi, "url": f"https://x.com/{budi}/status/1", "likes": 3}
    assert out[1]["url"] == f"https://www.threads.net/{ani}/post/AbC"
    assert out[2] == rows[2]
    assert rows[0]["author"] == "BudiKopi"  # input tidak diubah


def test_db_tools_cannot_read_author_handle_in_strict_mode() -> None:
    strict = reg.entity_for("social_posts", privacy_mode="strict")
    assert "author_handle" not in strict.fields
    assert "author_handle" not in strict.default_fields
    assert "author_handle" in reg.entity_for("social_posts").fields
    described = {e["name"]: e for e in reg.describe(privacy_mode="strict")}
    assert not any(f.startswith("author_handle:") for f in described["social_posts"]["fields"])
