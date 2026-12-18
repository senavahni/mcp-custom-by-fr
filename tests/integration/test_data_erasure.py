"""Hapus data atas permintaan (kebijakan scraping §7, F-06): `manage.py data-erase`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select

from mcp_marketing.core.errors import ValidationFailed
from mcp_marketing.models.browser import WebPage
from mcp_marketing.models.social import SocialPost
from mcp_marketing.server.services import Services
from mcp_marketing.services.data_erasure import count_matches, erase

PAGE = "https://contoh.id/profil/budi"


def _post(external_id: str, author: str, source: str = "x") -> SocialPost:
    return SocialPost(
        source=source,
        external_id=external_id,
        url=f"https://x.com/{author.lstrip('@')}/status/{external_id}",
        author_handle=author,
        text="kopi enak",
        posted_at=datetime(2026, 12, 1, tzinfo=UTC),
        provider="browser",
    )


async def _seed(services: Services) -> None:
    async with services.db.session() as s:
        s.add_all(
            [
                _post("1", "budi_kopi"),
                _post("2", "@Budi_Kopi"),
                _post("3", "budi_kopi", source="threads"),
                _post("4", "sari"),
            ]
        )
        s.add_all(
            [
                WebPage(url=PAGE, domain="contoh.id", status="ok"),
                WebPage(url="https://contoh.id/lain", domain="contoh.id", status="ok"),
            ]
        )


async def _remaining(services: Services) -> tuple[list[str], int]:
    async with services.db.session() as s:
        authors = sorted((await s.scalars(select(SocialPost.author_handle))).all())
        pages = await s.scalar(select(func.count()).select_from(WebPage))
    return [a or "" for a in authors], int(pages or 0)


async def test_dry_run_counts_without_deleting(services: Services) -> None:
    await _seed(services)
    async with services.db.session() as s:
        found = await count_matches(s, author="@BUDI_kopi", url=PAGE)
    assert (found.social_posts, found.web_pages) == (3, 1)
    assert await _remaining(services) == (["@Budi_Kopi", "budi_kopi", "budi_kopi", "sari"], 2)


async def test_erase_by_author_and_source(services: Services) -> None:
    await _seed(services)
    async with services.db.session() as s:
        deleted = await erase(s, author="budi_kopi", source="x")
    assert (deleted.social_posts, deleted.web_pages) == (2, 0)
    assert await _remaining(services) == (["budi_kopi", "sari"], 2)  # sisa: threads + orang lain


async def test_erase_by_url(services: Services) -> None:
    await _seed(services)
    async with services.db.session() as s:
        deleted = await erase(s, url=PAGE)
    assert (deleted.social_posts, deleted.web_pages) == (0, 1)
    assert (await _remaining(services))[1] == 1


@pytest.mark.parametrize("kwargs", [{}, {"author": " @ "}, {"url": "  "}])
async def test_requires_author_or_url(services: Services, kwargs: dict[str, str]) -> None:
    async with services.db.session() as s:
        with pytest.raises(ValidationFailed):
            await erase(s, **kwargs)
