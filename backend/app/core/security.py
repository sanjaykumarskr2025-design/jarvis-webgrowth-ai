"""Security utilities: bcrypt hashing, JWT access/refresh tokens, SSRF validation."""
from datetime import datetime, timedelta, timezone
import hashlib
import ipaddress
import secrets
import socket
from typing import Any, Dict, Optional
from urllib.parse import urlparse

import bcrypt
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError

from app.core.config import get_settings

_argon2_hasher = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)


def hash_password(plain_password: str) -> str:
    """Hash passwords using Argon2id (OWASP recommended)."""
    return _argon2_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify Argon2id hashes, with backward compatibility for legacy bcrypt hashes."""
    if not hashed_password:
        return False
    if hashed_password.startswith("$argon2"):
        try:
            return _argon2_hasher.verify(hashed_password, plain_password)
        except (VerifyMismatchError, InvalidHashError):
            return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def generate_token_string(length: int = 32) -> str:
    return secrets.token_urlsafe(length)


def sha256_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def create_access_token(
    subject: str,
    role: str,
    extra: Optional[Dict[str, Any]] = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(12),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(subject: str) -> tuple[str, datetime]:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(16),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expire


def decode_token(token: str, expected_type: str = "access") -> Dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Expected token type '{expected_type}'")
    return payload


class SSRFError(ValueError):
    """Raised when a URL fails SSRF / safety validation."""


def _is_forbidden_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_safe_url(url: str, *, resolve_dns: bool = True) -> str:
    """Validate that a target URL is safe to fetch (prevents SSRF).

    Allows only http/https schemes, blocks localhost/private/link-local/metadata
    addresses, and optionally resolves DNS to verify every returned IP is public.
    """
    settings = get_settings()
    if not url or not isinstance(url, str):
        raise SSRFError("URL is required.")

    cleaned = url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme not in {"http", "https"}:
        raise SSRFError("Only http:// and https:// URLs are permitted.")
    if not parsed.hostname:
        raise SSRFError("URL must include a valid hostname.")
    if parsed.username or parsed.password:
        raise SSRFError("Embedded credentials in URLs are not permitted.")

    hostname = parsed.hostname.lower()
    blocked_names = {
        "localhost",
        "metadata.google.internal",
        "metadata.azure.internal",
        "169.254.169.254",
    }
    if hostname in blocked_names and not settings.AUTOMATION_ALLOW_LOCALHOST_FOR_DEV:
        raise SSRFError(f"Access to internal host '{hostname}' is blocked for security.")

    # Direct IP check
    ip_obj = None
    try:
        ip_obj = ipaddress.ip_address(hostname)
    except ValueError:
        ip_obj = None

    if ip_obj is not None:
        if _is_forbidden_ip(ip_obj) and not (
            settings.AUTOMATION_ALLOW_LOCALHOST_FOR_DEV and ip_obj.is_loopback
        ):
            raise SSRFError(f"Access to non-public IP address '{hostname}' is blocked.")
        return cleaned

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror as exc:
            raise SSRFError(f"Hostname '{hostname}' could not be resolved: {exc}") from exc

        for entry in addr_info:
            ip_str = entry[4][0]
            try:
                ip_obj = ipaddress.ip_address(ip_str)
                if _is_forbidden_ip(ip_obj) and not (
                    settings.AUTOMATION_ALLOW_LOCALHOST_FOR_DEV and ip_obj.is_loopback
                ):
                    raise SSRFError(
                        f"Host '{hostname}' resolves to non-public IP '{ip_str}' and is blocked."
                    )
            except ValueError:
                continue

    return cleaned


def extract_domain(url: str) -> str:
    parsed = urlparse(url.strip())
    if not parsed.hostname:
        raise SSRFError("URL must include a valid hostname.")
    return parsed.hostname.lower()


async def safe_http_request(
    client,
    method: str,
    url: str,
    *,
    max_redirects: int = 5,
    timeout: float | None = None,
):
    """Perform an HTTP request validating every redirect hop against SSRF."""
    from urllib.parse import urljoin

    current_url = validate_safe_url(url, resolve_dns=True)
    for _ in range(max_redirects + 1):
        kwargs = {"follow_redirects": False}
        if timeout is not None:
            kwargs["timeout"] = timeout
        resp = await client.request(method, current_url, **kwargs)
        if resp.status_code in {301, 302, 303, 307, 308}:
            location = resp.headers.get("location")
            if not location:
                return resp
            next_url = urljoin(current_url, location)
            current_url = validate_safe_url(next_url, resolve_dns=True)
            continue
        return resp
    raise SSRFError(f"Exceeded maximum safe redirects ({max_redirects}).")
