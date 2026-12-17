"""Klien httpx untuk URL tidak tepercaya dengan alamat yang dipatok (TASK-25, DNS rebinding).

`PinnedBackend` me-resolve host satu kali lewat `ssrf.vetted_addresses`, menolak alamat internal,
lalu membuka koneksi TCP ke alamat yang sudah dicek itu. TLS tetap memakai nama host asli (SNI dan
verifikasi sertifikat), karena httpcore memanggil `start_tls(server_hostname=host)` sesudahnya.
Setiap redirect membuka koneksi baru lewat backend yang sama, jadi ikut dicek.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable
from typing import Any

import httpcore
import httpx

from mcp_marketing.services.browser.ssrf import vetted_addresses


class PinnedBackend(httpcore.AsyncNetworkBackend):
    def __init__(
        self,
        *,
        allow_private: bool = False,
        inner: httpcore.AsyncNetworkBackend | None = None,
        vet: Callable[..., Awaitable[list[str]]] = vetted_addresses,
    ) -> None:
        self.allow_private = allow_private
        self._inner = inner or httpcore.AnyIOBackend()
        self._vet = vet

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        addresses = await self._vet(host, allow_private=self.allow_private)
        return await self._inner.connect_tcp(
            addresses[0], port, timeout, local_address, socket_options
        )

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: Iterable[Any] | None = None,
    ) -> httpcore.AsyncNetworkStream:
        raise httpcore.ConnectError("unix socket tidak diizinkan untuk URL eksternal")

    async def sleep(self, seconds: float) -> None:
        await self._inner.sleep(seconds)


class PinnedTransport(httpx.AsyncHTTPTransport):
    """`AsyncHTTPTransport` biasa, tetapi pool koneksinya memakai `PinnedBackend`."""

    def __init__(self, backend: PinnedBackend) -> None:
        super().__init__()
        self._pool = httpcore.AsyncConnectionPool(
            ssl_context=httpx.create_ssl_context(), network_backend=backend
        )


def safe_http_client(*, allow_private: bool = False, **kwargs: Any) -> httpx.AsyncClient:
    """Klien untuk mengambil URL dari pengguna atau konten web (mis. robots.txt)."""
    transport = PinnedTransport(PinnedBackend(allow_private=allow_private))
    return httpx.AsyncClient(transport=transport, trust_env=False, **kwargs)
