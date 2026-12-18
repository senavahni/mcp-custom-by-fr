"""Hapus data satu orang atau satu halaman atas permintaan (kebijakan scraping §7, F-06).

Post sosmed dicocokkan dengan `author_handle` (tanpa `@`, tidak peka huruf besar), opsional per
`source`; halaman web dengan `url` atau `final_url` persis. `sentiment_results` ikut terhapus lewat
`ON DELETE CASCADE`. Salinan di `result_items` kedaluwarsa sendiri (`RESULT_TTL_DAYS`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from mcp_marketing.core.errors import ValidationFailed
from mcp_marketing.models.browser import WebPage
from mcp_marketing.models.social import SocialPost


@dataclass(frozen=True)
class ErasureCount:
    social_posts: int
    web_pages: int


def _normalize_handle(handle: str) -> str:
    return handle.strip().lstrip("@").lower()


def _post_filter(author: str | None, source: str | None) -> ColumnElement[bool] | None:
    if author is None:
        return None
    cond = func.lower(func.ltrim(SocialPost.author_handle, "@")) == _normalize_handle(author)
    return cond if source is None else cond & (SocialPost.source == source)


def _page_filter(url: str | None) -> ColumnElement[bool] | None:
    if url is None:
        return None
    return or_(WebPage.url == url.strip(), WebPage.final_url == url.strip())


def _validate(author: str | None, url: str | None) -> None:
    if not (author and _normalize_handle(author)) and not (url and url.strip()):
        raise ValidationFailed("isi --author atau --url")


async def _count(session: AsyncSession, model: Any, cond: ColumnElement[bool] | None) -> int:
    if cond is None:
        return 0
    return int(await session.scalar(select(func.count()).select_from(model).where(cond)) or 0)


async def _delete(session: AsyncSession, model: Any, cond: ColumnElement[bool] | None) -> int:
    if cond is None:
        return 0
    result = await session.execute(delete(model).where(cond).returning(model.id))
    return len(result.all())


async def count_matches(
    session: AsyncSession,
    *,
    author: str | None = None,
    source: str | None = None,
    url: str | None = None,
) -> ErasureCount:
    _validate(author, url)
    return ErasureCount(
        await _count(session, SocialPost, _post_filter(author, source)),
        await _count(session, WebPage, _page_filter(url)),
    )


async def erase(
    session: AsyncSession,
    *,
    author: str | None = None,
    source: str | None = None,
    url: str | None = None,
) -> ErasureCount:
    _validate(author, url)
    return ErasureCount(
        await _delete(session, SocialPost, _post_filter(author, source)),
        await _delete(session, WebPage, _page_filter(url)),
    )
