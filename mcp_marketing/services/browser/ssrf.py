"""Guard SSRF: hanya http/https ke alamat publik (cek ulang setelah redirect).

Alamat private/loopback/link-local/metadata ditolak kecuali `SCRAPE_ALLOW_PRIVATE_NETWORK=true`.
"""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
from urllib.parse import urlsplit

from mcp_marketing.core.errors import Forbidden, ValidationFailed

ALLOWED_SCHEMES = frozenset({"http", "https"})
METADATA_HOSTS = frozenset({"metadata.google.internal", "metadata"})
_NUMERIC_HOST = re.compile(r"[0-9a-fx.]+", re.IGNORECASE)


def _blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def parse_http_url(url: str) -> tuple[str, str]:
    """Kembalikan `(scheme, host)`; tolak skema selain http/https."""
    try:
        parts = urlsplit(url.strip())
    except ValueError:
        raise ValidationFailed(f"URL tidak valid: {url[:200]}") from None
    if parts.scheme.lower() not in ALLOWED_SCHEMES or not parts.hostname:
        raise ValidationFailed("Hanya URL http/https yang diizinkan", details={"url": url[:200]})
    return parts.scheme.lower(), parts.hostname.lower()


def ip_literal(host: str) -> str | None:
    """Alamat IP bila `host` sudah berupa IP, termasuk bentuk IPv4 yang dibaca browser
    (`2130706433`, `0x7f.1`, `0177.0.0.1`, `127.1`); None bila host berupa nama."""
    bare = host.strip("[]")
    try:
        return str(ipaddress.ip_address(bare))
    except ValueError:
        pass
    if _NUMERIC_HOST.fullmatch(bare):
        try:
            return socket.inet_ntoa(socket.inet_aton(bare))
        except OSError:
            return None
    return None


async def resolve(host: str) -> list[str]:
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise ValidationFailed(f"Host tidak dapat di-resolve: {host}") from None
    return sorted({str(info[4][0]) for info in infos})


async def vetted_addresses(host: str, *, allow_private: bool = False) -> list[str]:
    """Resolve `host` sekali dan kembalikan alamatnya; `Forbidden` bila ada yang internal.

    Pemanggil yang membuka koneksi sendiri harus memakai alamat hasil fungsi ini, bukan me-resolve
    ulang, supaya DNS rebinding (jawaban DNS kedua menunjuk ke alamat internal) tidak bisa lolos.
    """
    host = host.lower()
    if not allow_private and host in METADATA_HOSTS:
        raise Forbidden(f"Host diblokir (metadata): {host}", details={"reason": "ssrf_denied"})
    literal = ip_literal(host)
    addresses = [literal] if literal else await resolve(host)
    if allow_private:
        return addresses
    for addr in addresses:
        if _blocked_ip(ipaddress.ip_address(addr)):
            raise Forbidden(
                f"Alamat private/internal tidak diizinkan: {host}",
                details={"reason": "ssrf_denied", "address": addr},
            )
    return addresses


async def check_url(url: str, *, allow_private: bool = False) -> None:
    """Lempar `Forbidden` (code FORBIDDEN, status halaman `ssrf_denied`) bila tujuan tidak aman."""
    _, host = parse_http_url(url)
    if allow_private:
        return
    await vetted_addresses(host)
