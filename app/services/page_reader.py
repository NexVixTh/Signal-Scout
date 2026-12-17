import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit

import httpx

from app.config import settings


def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
        raise ValueError("Only absolute HTTP and HTTPS URLs are allowed")
    if parts.username or parts.password:
        raise ValueError("URLs containing credentials are not allowed")
    host = parts.hostname.lower().rstrip(".")
    if ":" in host:
        host = f"[{host}]"
    port = parts.port
    netloc = host if port is None or (parts.scheme.lower(), port) in {("http", 80), ("https", 443)} else f"{host}:{port}"
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), netloc, path, "", ""))


def validate_public_url(url: str) -> str:
    original = urlsplit(url.strip())
    if original.username or original.password:
        raise ValueError("URLs containing credentials are not allowed")
    normalized = normalize_url(url)
    parts = urlsplit(normalized)
    host = parts.hostname
    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            addresses = {
                ipaddress.ip_address(record[4][0])
                for record in socket.getaddrinfo(host, parts.port or (443 if parts.scheme == "https" else 80))
            }
        except (OSError, ValueError) as exc:
            raise ValueError("URL host could not be resolved safely") from exc
    if not addresses or any(
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_reserved
        or address.is_unspecified
        or address.is_multicast
        for address in addresses
    ):
        raise ValueError("Private, loopback, and reserved network destinations are not allowed")
    return normalized


def fetch_jina_text(url: str) -> str:
    safe_url = validate_public_url(url)
    response = httpx.get(
        f"https://r.jina.ai/{safe_url}",
        timeout=settings.request_timeout_seconds,
        follow_redirects=False,
        headers={"Accept": "text/plain"},
    )
    response.raise_for_status()
    return response.text[: settings.max_source_chars]


def read_page(url: str, initial_text: str) -> str:
    text = (initial_text or "")[: settings.max_source_chars]
    if len(text.strip()) >= 300:
        return text
    return fetch_jina_text(url)
