"""TASK-25: SSRF guard. 10+ vektor alamat internal, DNS rebinding, dan redirect ke alamat internal."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import httpcore
import httpx
import pytest

from mcp_marketing.core.errors import Forbidden, ValidationFailed
from mcp_marketing.services.browser import ssrf
from mcp_marketing.services.browser.politeness import RobotsCache
from mcp_marketing.services.browser.safe_http import PinnedBackend, PinnedTransport
from mcp_marketing.services.browser.ssrf import check_url, ip_literal, vetted_addresses

PUBLIC = "93.184.216.34"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/admin",
        "http://localhost:4100/mcp",
        "http://10.0.0.5/",
        "http://172.16.3.4/",
        "http://192.168.1.1/router",
        "http://169.254.169.254/latest/meta-data/",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://0.0.0.0/",
        "http://2130706433/",  # 127.0.0.1 dalam bentuk desimal
        "http://0x7f.0.0.1/",  # heksadesimal
        "http://0177.0.0.1/",  # oktal
        "http://127.1/",  # singkatan
        "http://[fe80::1]/",
    ],
)
async def test_internal_targets_are_forbidden(url: str) -> None:
    with pytest.raises(Forbidden):
        await check_url(url)


@pytest.mark.parametrize(
    "url", ["file:///etc/passwd", "gopher://127.0.0.1:6379/_x", "ftp://example.com/", "http://"]
)
async def test_non_http_schemes_are_invalid(url: str) -> None:
    with pytest.raises(ValidationFailed):
        await check_url(url)


@pytest.mark.parametrize(
    ("host", "expected"),
    [
        ("2130706433", "127.0.0.1"),
        ("0x7f.1", "127.0.0.1"),
        ("8.8.8.8", "8.8.8.8"),
        ("[::1]", "::1"),
        ("example.com", None),
        ("deadbeef", None),
        ("cafe.de", None),
    ],
)
def test_ip_literal_reads_browser_ipv4_forms(host: str, expected: str | None) -> None:
    assert ip_literal(host) == expected


async def test_allow_private_switch_skips_checks() -> None:
    await check_url("http://127.0.0.1/", allow_private=True)
    assert await vetted_addresses("127.0.0.1", allow_private=True) == ["127.0.0.1"]


async def test_any_internal_address_in_dns_answer_is_forbidden(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def mixed(host: str) -> list[str]:
        return [PUBLIC, "10.1.2.3"]

    monkeypatch.setattr(ssrf, "resolve", mixed)
    with pytest.raises(Forbidden):
        await check_url("http://campur.example/")


class RecordingBackend(httpcore.AsyncMockBackend):
    """Backend palsu: mencatat alamat yang benar-benar dihubungi."""

    def __init__(self, responses: list[bytes]) -> None:
        super().__init__(responses)
        self.connected: list[str] = []

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        self.connected.append(host)
        return await super().connect_tcp(host, port, timeout, local_address, socket_options)


class RebindingDns:
    """Jawaban pertama alamat publik, jawaban berikutnya alamat internal."""

    def __init__(self) -> None:
        self.calls = 0

    async def __call__(self, host: str) -> list[str]:
        self.calls += 1
        return [PUBLIC] if self.calls == 1 else ["127.0.0.1"]


def _client(inner: RecordingBackend) -> httpx.AsyncClient:
    backend = PinnedBackend(inner=inner)
    return httpx.AsyncClient(transport=PinnedTransport(backend))


async def test_connection_uses_the_vetted_address(monkeypatch: pytest.MonkeyPatch) -> None:
    dns = RebindingDns()
    monkeypatch.setattr(ssrf, "resolve", dns)
    inner = RecordingBackend([b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok"])
    async with _client(inner) as http:
        resp = await http.get("http://rebind.example/robots.txt")
    assert resp.text == "ok"
    assert inner.connected == [PUBLIC] and dns.calls == 1


async def test_rebinding_on_next_connection_is_forbidden(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ssrf, "resolve", RebindingDns())
    inner = RecordingBackend([b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"])
    async with _client(inner) as http:
        await http.get("http://rebind.example/a")
        with pytest.raises(Forbidden):
            await http.get("http://rebind.example/b")
    assert inner.connected == [PUBLIC]


async def test_redirect_to_metadata_is_forbidden(monkeypatch: pytest.MonkeyPatch) -> None:
    async def public(host: str) -> list[str]:
        return [PUBLIC]

    monkeypatch.setattr(ssrf, "resolve", public)
    inner = RecordingBackend(
        [
            b"HTTP/1.1 302 Found\r\nLocation: http://169.254.169.254/latest\r\n"
            b"Content-Length: 0\r\n\r\n"
        ]
    )
    async with _client(inner) as http:
        with pytest.raises(Forbidden):
            await http.get("http://jahat.example/robots.txt", follow_redirects=True)
    assert inner.connected == [PUBLIC]


async def test_robots_fetch_through_pinned_client_blocks_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def public(host: str) -> list[str]:
        return [PUBLIC]

    monkeypatch.setattr(ssrf, "resolve", public)
    inner = RecordingBackend(
        [b"HTTP/1.1 301 Moved\r\nLocation: http://10.0.0.1/robots.txt\r\nContent-Length: 0\r\n\r\n"]
    )
    async with _client(inner) as http:
        with pytest.raises(Forbidden):
            await RobotsCache(http).allowed("http://jahat.example/page")
