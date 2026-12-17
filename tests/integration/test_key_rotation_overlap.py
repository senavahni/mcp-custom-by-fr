"""Rotasi key klien dengan masa tumpang (TASK-25): key lama tetap diterima sampai kedaluwarsa."""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import update

from mcp_marketing.core.errors import ValidationFailed
from mcp_marketing.main import Services
from mcp_marketing.models import ApiClient
from mcp_marketing.server.auth import Authenticator
from mcp_marketing.services.clients import revoke_client, rotate_client
from mcp_marketing.utils.time import now
from tests.integration.conftest import make_client


def _auth(services: Services) -> Authenticator:
    return Authenticator(services.settings, services.db, cache_ttl_s=0)


async def _rotate(services: Services, name: str, overlap_hours: int) -> str:
    async with services.db.session() as session:
        created = await rotate_client(
            session,
            name,
            pepper=services.settings.mcp_key_pepper.get_secret_value(),
            overlap_hours=overlap_hours,
        )
    return created.key


def _bearer(key: str) -> str:
    return f"Bearer {key}"


async def test_overlap_keeps_old_key_until_expiry(services: Services) -> None:
    old_key, _ = await make_client(services, name="overlap")
    new_key = await _rotate(services, "overlap", overlap_hours=24)
    auth = _auth(services)

    assert (await auth.authenticate(_bearer(old_key))) is not None
    assert (await auth.authenticate(_bearer(new_key))) is not None

    async with services.db.session() as session:
        await session.execute(
            update(ApiClient)
            .where(ApiClient.name == "overlap")
            .values(prev_key_expires_at=now() - timedelta(seconds=1))
        )
    assert (await auth.authenticate(_bearer(old_key))) is None
    assert (await auth.authenticate(_bearer(new_key))) is not None


async def test_rotate_without_overlap_kills_old_key(services: Services) -> None:
    old_key, _ = await make_client(services, name="nooverlap")
    new_key = await _rotate(services, "nooverlap", overlap_hours=0)
    auth = _auth(services)
    assert (await auth.authenticate(_bearer(old_key))) is None
    assert (await auth.authenticate(_bearer(new_key))) is not None


async def test_second_rotation_replaces_previous_key(services: Services) -> None:
    first, _ = await make_client(services, name="twice")
    second = await _rotate(services, "twice", overlap_hours=24)
    third = await _rotate(services, "twice", overlap_hours=24)
    auth = _auth(services)
    assert (await auth.authenticate(_bearer(first))) is None
    assert (await auth.authenticate(_bearer(second))) is not None
    assert (await auth.authenticate(_bearer(third))) is not None


async def test_revoke_ends_overlap(services: Services) -> None:
    old_key, _ = await make_client(services, name="revoked")
    new_key = await _rotate(services, "revoked", overlap_hours=24)
    async with services.db.session() as session:
        client = await revoke_client(session, "revoked")
        assert client.prev_key_prefix is None
    auth = _auth(services)
    assert (await auth.authenticate(_bearer(old_key))) is None
    assert (await auth.authenticate(_bearer(new_key))) is None


@pytest.mark.parametrize("hours", [-1, 169])
async def test_overlap_hours_out_of_range_rejected(services: Services, hours: int) -> None:
    await make_client(services, name=f"range{hours}".replace("-", "m"))
    with pytest.raises(ValidationFailed):
        await _rotate(services, f"range{hours}".replace("-", "m"), overlap_hours=hours)
