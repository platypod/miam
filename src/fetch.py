"""Downloads a public web page for a user, and nothing else.

The address comes from a user, so it must not reach the machines around the server.
The check is made on the resolved address at connection time: redirects, and names
that change their answer between two lookups, go through it too.
"""

import asyncio
import ipaddress
import socket
from collections.abc import Callable

import httpcore
import httpx

MAX_BYTES = 5_000_000
PORTS = {80, 443}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Miam; +https://github.com/platypod/miam)",
    "Accept-Language": "fr,en;q=0.8",
}


class FetchError(Exception):
    pass


def is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    # IPv6 forms that carry an IPv4 address: judge the address inside.
    if isinstance(ip, ipaddress.IPv6Address):
        inner = ip.ipv4_mapped or ip.sixtofour
        if ip in ipaddress.ip_network("64:ff9b::/96"):
            inner = ipaddress.ip_address(int(ip) & 0xFFFFFFFF)
        if inner:
            ip = inner
    return ip.is_global and not ip.is_multicast


class _PublicOnly(httpcore.AsyncNetworkBackend):
    def __init__(self) -> None:
        self._real = httpcore.AnyIOBackend()

    async def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        if port not in PORTS:
            raise httpcore.ConnectError("port not allowed")
        try:
            found = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError as e:
            raise httpcore.ConnectError(str(e)) from e
        addresses = list(dict.fromkeys(info[4][0] for info in found))
        # One private answer is enough to refuse the name altogether.
        if not addresses or not all(is_public(a) for a in addresses):
            raise httpcore.ConnectError("address not allowed")
        error: Exception | None = None
        for address in addresses[:4]:
            try:
                return await self._real.connect_tcp(address, port, timeout, local_address, socket_options)
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as e:
                error = e
        raise error or httpcore.ConnectError("no address")

    async def connect_unix_socket(self, *args, **kwargs):
        raise httpcore.ConnectError("not allowed")

    async def sleep(self, seconds: float) -> None:
        await self._real.sleep(seconds)


class PublicTransport(httpx.AsyncHTTPTransport):
    def __init__(self) -> None:
        super().__init__(trust_env=False)
        self._pool = httpcore.AsyncConnectionPool(
            ssl_context=httpx.create_ssl_context(), network_backend=_PublicOnly()
        )


async def _get(url: str, accept: str, limit: int) -> tuple[httpx.Response, bytes]:
    try:
        async with asyncio.timeout(20):
            async with httpx.AsyncClient(
                transport=PublicTransport(), headers={**HEADERS, "Accept": accept}, timeout=10,
                follow_redirects=True, max_redirects=5, trust_env=False,
            ) as client, client.stream("GET", url) as response:
                if response.status_code != 200:
                    raise FetchError(f"status {response.status_code}")
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    body += chunk
                    if len(body) > limit:
                        raise FetchError("too large")
                return response, bytes(body)
    except (httpx.HTTPError, httpx.InvalidURL, TimeoutError, UnicodeError, ValueError) as e:
        raise FetchError(str(e)) from e


async def fetch_page(url: str) -> tuple[str, str]:
    """The page's HTML and its final address."""
    response, body = await _get(url, "text/html,application/xhtml+xml", MAX_BYTES)
    try:
        if response.charset_encoding:
            return body.decode(response.charset_encoding, "replace"), str(response.url)
        try:
            return body.decode(), str(response.url)
        except UnicodeDecodeError:  # an old page, that says nothing or says it inside
            return body.decode("cp1252", "replace"), str(response.url)
    except LookupError as e:
        raise FetchError(str(e)) from e


async def fetch_image(url: str) -> bytes:
    return (await _get(url, "image/webp,image/jpeg,image/png", 15_000_000))[1]


async def follow(url: str, enough: Callable[[str], bool]) -> str:
    """Follow a short link until an address is `enough`, without opening that one."""
    try:
        async with asyncio.timeout(20):
            async with httpx.AsyncClient(
                transport=PublicTransport(), headers=HEADERS, timeout=10, trust_env=False
            ) as client:
                for _ in range(5):
                    async with client.stream("GET", url) as response:
                        if not response.is_redirect:
                            return url
                        url = str(response.next_request.url)
                    if enough(url):
                        return url
        return url
    except (httpx.HTTPError, httpx.InvalidURL, TimeoutError, UnicodeError, ValueError) as e:
        raise FetchError(str(e)) from e
