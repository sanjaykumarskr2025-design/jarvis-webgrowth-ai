"""Website management, ownership verification, and availability checking."""
from datetime import datetime, timezone
import time
from typing import Optional

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    SSRFError,
    extract_domain,
    generate_token_string,
    safe_http_request,
    validate_safe_url,
)
from app.models.entities import Website, WebsiteVerification
from app.repositories.repos import WebsiteRepository
from app.services.audit_service import record_audit_log
from app.services.notification_service import create_notification


def create_website(
    db: Session,
    *,
    owner_id: int,
    name: str,
    url: str,
    description: str,
    is_authorized_for_testing: bool,
    ip_address: Optional[str] = None,
) -> Website:
    try:
        safe_url = validate_safe_url(url, resolve_dns=False)
        domain = extract_domain(safe_url)
    except SSRFError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    existing = (
        db.query(Website)
        .filter(Website.owner_id == owner_id, Website.domain == domain)
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Domain '{domain}' is already registered under your account.",
        )

    website = Website(
        owner_id=owner_id,
        name=name.strip(),
        url=safe_url,
        domain=domain,
        description=description.strip(),
        is_authorized_for_testing=is_authorized_for_testing,
        tracking_key=f"jw_{generate_token_string(20)}",
    )
    db.add(website)
    db.commit()
    db.refresh(website)

    record_audit_log(
        db,
        user_id=owner_id,
        action="website.create",
        resource_type="website",
        resource_id=str(website.id),
        ip_address=ip_address,
        details={"domain": domain, "authorized_for_testing": is_authorized_for_testing},
    )
    return website


def verification_instructions(method: str, domain: str, token: str) -> str:
    if method == "meta_tag":
        return f'Add <meta name="jarvis-verification" content="{token}" /> to the <head> of https://{domain}/'
    if method == "well_known_file":
        return f"Host a plain-text file containing '{token}' at https://{domain}/.well-known/jarvis-verify.txt"
    return f"Create a DNS TXT record on {domain} with value: jarvis-verify={token}"


def initiate_verification(db: Session, *, website: Website, method: str) -> WebsiteVerification:
    token = f"jarvis-{generate_token_string(24)}"
    verification = WebsiteVerification(
        website_id=website.id,
        method=method,
        token=token,
        verified=False,
    )
    db.add(verification)
    db.commit()
    db.refresh(verification)
    return verification


async def check_verification(db: Session, *, website: Website, verification: WebsiteVerification) -> WebsiteVerification:
    settings = get_settings()
    try:
        validate_safe_url(website.url, resolve_dns=True)
    except SSRFError as exc:
        verification.last_error = f"Security validation failed: {exc}"
        db.commit()
        return verification

    found = False
    error_msg = None
    try:
        async with httpx.AsyncClient(
            timeout=10.0,
            follow_redirects=False,
            headers={"User-Agent": settings.AUTOMATION_USER_AGENT},
        ) as client:
            if verification.method == "meta_tag":
                resp = await client.get(website.url)
                found = verification.token in resp.text
                if not found:
                    error_msg = f"Meta tag token not found on {website.url} (HTTP {resp.status_code})."
            elif verification.method == "well_known_file":
                target = f"{website.url.rstrip('/')}/.well-known/jarvis-verify.txt"
                resp = await client.get(target)
                found = resp.status_code == 200 and verification.token in resp.text
                if not found:
                    error_msg = f"Token not found at {target} (HTTP {resp.status_code})."
            else:
                error_msg = (
                    "DNS TXT automated verification requires a DNS resolver package (dnspython). "
                    "Use meta_tag or well_known_file for live verification."
                )
    except Exception as exc:
        error_msg = f"Verification request failed: {exc}"

    if found:
        verification.verified = True
        verification.verified_at = datetime.now(timezone.utc)
        verification.last_error = None
        website.is_verified = True
        website.is_authorized_for_testing = True
        create_notification(
            db,
            user_id=website.owner_id,
            website_id=website.id,
            category="system",
            severity="info",
            title=f"Ownership verified: {website.domain}",
            message=f"Website {website.name} ownership was verified via {verification.method}.",
        )
    else:
        verification.last_error = error_msg

    db.commit()
    db.refresh(verification)
    return verification


async def ping_website_status(db: Session, *, website: Website) -> Website:
    settings = get_settings()
    try:
        safe_url = validate_safe_url(website.url, resolve_dns=True)
    except SSRFError as exc:
        website.status = "degraded"
        website.last_checked_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    previous_status = website.status
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(
            timeout=12.0,
            follow_redirects=False,
            headers={"User-Agent": settings.AUTOMATION_USER_AGENT},
        ) as client:
            resp = await safe_http_request(
                client,
                "GET",
                safe_url,
                max_redirects=settings.AUTOMATION_MAX_REDIRECTS,
            )
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        website.last_http_status = resp.status_code
        website.last_response_time_ms = elapsed_ms
        if resp.status_code < 400:
            website.status = "online" if elapsed_ms < 2500 else "degraded"
        else:
            website.status = "degraded" if resp.status_code < 500 else "offline"
    except Exception:
        website.last_http_status = None
        website.last_response_time_ms = round((time.perf_counter() - start) * 1000, 2)
        website.status = "offline"

    website.last_checked_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(website)

    if website.status == "offline" and previous_status != "offline":
        create_notification(
            db,
            user_id=website.owner_id,
            website_id=website.id,
            category="downtime",
            severity="critical",
            title=f"Downtime alert: {website.domain}",
            message=f"{website.name} did not respond normally during health check (HTTP {website.last_http_status}).",
        )
    return website


def get_owned_website(db: Session, website_id: int, user_id: int, is_admin: bool = False) -> Website:
    website = WebsiteRepository(db).get_for_user(website_id, user_id, is_admin=is_admin)
    if not website:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Website not found.")
    return website
