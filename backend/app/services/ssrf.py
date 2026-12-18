import asyncio
import hashlib
import ipaddress
import socket
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import httpx

from app.core.config import settings
from app.core.errors import AppError

TRACKING_PARAM_PREFIXES = ("utm_", "adjust_")
TRACKING_PARAM_EXACT = {
    "fbclid",
    "gclid",
    "yclid",
    "mc_cid",
    "mc_eid",
    "boutiqueid",
    "merchantid",
    "srsltid",
    "ref",
    "ref_",
    "tag",
    "dclid",
    "msclkid",
}

DnsResolver = Callable[[str, int], list[str]]


@dataclass(frozen=True)
class FetchedPage:
    final_url: str
    content_type: str
    body: bytes


class SafePageFetcher(Protocol):
    async def fetch_html(self, url: str) -> FetchedPage: ...


def _is_raw_ip(hostname: str) -> bool:
    cleaned = hostname.strip("[]")
    try:
        ipaddress.ip_address(cleaned)
        return True
    except ValueError:
        return False


def is_allowed_domain(hostname: str, allowlist: list[str] | None = None) -> bool:
    domains = allowlist if allowlist is not None else settings.product_allowed_domains_list
    host = hostname.lower().rstrip(".")
    for allowed in domains:
        allowed_clean = allowed.lower().rstrip(".")
        if host == allowed_clean or host.endswith(f".{allowed_clean}"):
            return True
    return False


def normalize_product_url(raw_url: str, allowlist: list[str] | None = None) -> str:
    try:
        parts = urlsplit(raw_url.strip())
    except ValueError as exc:
        raise AppError(
            code="INVALID_PRODUCT_URL",
            message="Geçersiz ürün bağlantısı.",
            status_code=422,
        ) from exc

    if parts.scheme.lower() != "https":
        raise AppError(
            code="INVALID_PRODUCT_URL",
            message="Yalnızca HTTPS ürün bağlantıları desteklenir.",
            status_code=422,
        )

    if parts.username or parts.password:
        raise AppError(
            code="INVALID_PRODUCT_URL",
            message="Geçersiz ürün bağlantısı.",
            status_code=422,
        )

    try:
        port = parts.port
    except ValueError as exc:
        raise AppError(
            code="INVALID_PRODUCT_URL",
            message="Geçersiz bağlantı portu.",
            status_code=422,
        ) from exc

    if port not in (None, 443):
        raise AppError(
            code="INVALID_PRODUCT_URL",
            message="Yalnızca standart HTTPS portu (443) desteklenir.",
            status_code=422,
        )

    hostname = (parts.hostname or "").lower().rstrip(".")
    if not hostname or _is_raw_ip(hostname):
        raise AppError(
            code="SSRF_BLOCKED",
            message="IP adresi veya geçersiz alan adı içeren bağlantılar engellendi.",
            status_code=422,
        )

    if not is_allowed_domain(hostname, allowlist):
        raise AppError(
            code="DOMAIN_NOT_ALLOWED",
            message="Bu mağaza alan adı henüz desteklenmiyor. Ekran görüntüsü yükleyebilirsiniz.",
            status_code=422,
        )

    filtered_query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=False)
        if not k.lower().startswith(TRACKING_PARAM_PREFIXES)
        and k.lower() not in TRACKING_PARAM_EXACT
    ]
    filtered_query.sort(key=lambda item: (item[0], item[1]))
    normalized_query = urlencode(filtered_query)
    normalized_path = parts.path or "/"

    return urlunsplit(("https", hostname, normalized_path, normalized_query, ""))


def compute_url_hash(normalized_url: str) -> str:
    return hashlib.sha256(normalized_url.encode("utf-8")).hexdigest()


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str.split("%")[0])
    except ValueError:
        return True

    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped

    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
        or not addr.is_global
    )


def default_dns_resolver(hostname: str, port: int) -> list[str]:
    infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    ips: list[str] = []
    for info in infos:
        sockaddr = info[4]
        if sockaddr:
            ips.append(str(sockaddr[0]))
    return ips


async def resolve_and_validate_host(
    hostname: str,
    resolver: DnsResolver | None = None,
) -> str:
    resolve_fn = resolver or default_dns_resolver
    try:
        ips = await asyncio.to_thread(resolve_fn, hostname, 443)
    except OSError as exc:
        raise AppError(
            code="PRODUCT_FETCH_FAILED",
            message="Ürün sayfası alan adı çözümlenemedi.",
            status_code=422,
        ) from exc

    if not ips:
        raise AppError(
            code="SSRF_BLOCKED",
            message="Alan adı için geçerli IP adresi bulunamadı.",
            status_code=422,
        )

    for ip_str in ips:
        if _is_forbidden_ip(ip_str):
            raise AppError(
                code="SSRF_BLOCKED",
                message="Güvenlik nedeniyle özel ağ veya yerel adreslere erişim engellendi.",
                status_code=422,
            )

    return ips[0]


def _build_pinned_url(normalized_url: str, pinned_ip: str) -> str:
    parts = urlsplit(normalized_url)
    ip_host = f"[{pinned_ip}]" if ":" in pinned_ip else pinned_ip
    return urlunsplit(("https", ip_host, parts.path, parts.query, ""))


class HttpxSafePageFetcher:
    """Fetches allowlisted HTTPS pages with DNS pinning and per-hop redirect validation."""

    def __init__(
        self,
        *,
        dns_resolver: DnsResolver | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        allowlist: list[str] | None = None,
    ) -> None:
        self._dns_resolver = dns_resolver
        self._transport = transport
        self._allowlist = allowlist

    async def fetch_html(self, url: str) -> FetchedPage:
        current_url = normalize_product_url(url, self._allowlist)
        max_redirects = settings.product_max_redirects
        max_bytes = settings.product_fetch_max_bytes
        timeout = settings.product_fetch_timeout_seconds

        async with httpx.AsyncClient(
            follow_redirects=False,
            timeout=httpx.Timeout(timeout),
            transport=self._transport,
        ) as client:
            for _ in range(max_redirects + 1):
                parts = urlsplit(current_url)
                hostname = parts.hostname or ""
                pinned_ip = await resolve_and_validate_host(hostname, self._dns_resolver)
                pinned_url = _build_pinned_url(current_url, pinned_ip)

                headers = {
                    "Host": hostname,
                    "User-Agent": "StyloAIBot/1.0 (+https://styloai.app)",
                    "Accept": "text/html,application/xhtml+xml",
                    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
                }

                try:
                    async with client.stream(
                        "GET",
                        pinned_url,
                        headers=headers,
                        extensions={"sni_hostname": hostname},
                    ) as response:
                        if response.status_code in (301, 302, 303, 307, 308):
                            location = response.headers.get("location")
                            if not location:
                                raise AppError(
                                    code="PRODUCT_FETCH_FAILED",
                                    message="Ürün yönlendirmesi eksik.",
                                    status_code=422,
                                )
                            next_url = urljoin(current_url, location)
                            current_url = normalize_product_url(next_url, self._allowlist)
                            continue

                        if response.status_code >= 400:
                            raise AppError(
                                code="PRODUCT_FETCH_FAILED",
                                message=(
                                    "Ürün sayfası okunamadı. Ekran görüntüsü yükleyebilirsiniz."
                                ),
                                status_code=422,
                            )

                        content_length = response.headers.get("content-length")
                        if content_length and content_length.isdigit():
                            if int(content_length) > max_bytes:
                                raise AppError(
                                    code="PRODUCT_PAGE_TOO_LARGE",
                                    message="Ürün sayfası boyutu izin verilen sınırı aşıyor.",
                                    status_code=422,
                                )

                        chunks: list[bytes] = []
                        total = 0
                        async for chunk in response.aiter_bytes():
                            total += len(chunk)
                            if total > max_bytes:
                                raise AppError(
                                    code="PRODUCT_PAGE_TOO_LARGE",
                                    message="Ürün sayfası boyutu izin verilen sınırı aşıyor.",
                                    status_code=422,
                                )
                            chunks.append(chunk)

                        content_type = response.headers.get("content-type", "")
                        return FetchedPage(
                            final_url=current_url,
                            content_type=content_type,
                            body=b"".join(chunks),
                        )
                except httpx.TimeoutException as exc:
                    raise AppError(
                        code="PRODUCT_FETCH_TIMEOUT",
                        message="Ürün sayfası zaman aşımına uğradı.",
                        status_code=504,
                    ) from exc
                except httpx.HTTPError as exc:
                    raise AppError(
                        code="PRODUCT_FETCH_FAILED",
                        message="Ürün sayfasına bağlanılamadı.",
                        status_code=422,
                    ) from exc

        raise AppError(
            code="TOO_MANY_REDIRECTS",
            message="Ürün bağlantısı çok fazla yönlendirme içeriyor.",
            status_code=422,
        )


def get_safe_page_fetcher() -> SafePageFetcher:
    return HttpxSafePageFetcher()
