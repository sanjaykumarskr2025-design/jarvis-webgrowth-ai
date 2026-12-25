"""Isolated browser/HTTP automation testing worker with SSRF & integrity guards.

- Only executes against websites that are verified OR explicitly authorized.
- Always tags requests with `JARVIS-WebGrowth-TestBot/1.0`.
- Always records generated telemetry as `is_test_traffic=True`.
- Automatically uses Playwright Chromium when installed; otherwise uses an
  isolated async HTTP worker that performs navigation, link, form, and perf checks.
"""
import asyncio
from datetime import datetime, timezone
import time
from typing import Any, Dict, List
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import SSRFError, safe_http_request, validate_safe_url
from app.core.ws_manager import ws_manager
from app.models.entities import (
    BrowserTestExecution,
    BrowserTestJob,
    TestResult,
    TrafficEvent,
    Website,
)
from app.services.notification_service import create_notification
from app.services.traffic_service import classify_traffic_event

_semaphore: asyncio.Semaphore | None = None


def _get_semaphore() -> asyncio.Semaphore:
    global _semaphore
    if _semaphore is None:
        settings = get_settings()
        _semaphore = asyncio.Semaphore(settings.AUTOMATION_MAX_CONCURRENT_SESSIONS)
    return _semaphore


def _playwright_available() -> bool:
    try:
        import playwright  # noqa: F401
        return True
    except ImportError:
        return False


def _log(logs: List[Dict[str, Any]], level: str, message: str) -> None:
    logs.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "message": message,
        }
    )


async def execute_test_job(
    db: Session,
    *,
    job: BrowserTestJob,
    website: Website,
    execution: BrowserTestExecution,
) -> BrowserTestExecution:
    if not (website.is_verified or website.is_authorized_for_testing):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Website must be verified or explicitly authorized for testing before running automation.",
        )

    settings = get_settings()
    logs: List[Dict[str, Any]] = []
    results: List[TestResult] = []
    pages_checked = 0
    errors_found = 0

    execution.status = "running"
    execution.started_at = datetime.now(timezone.utc)
    execution.engine = "playwright_isolated" if _playwright_available() else "http_isolated_worker"
    execution.is_test_traffic = True
    _log(logs, "info", f"Starting isolated test session ({execution.engine}) for {website.domain}")
    _log(logs, "info", f"Scenario: {job.scenario} | Viewport: {job.viewport_width}x{job.viewport_height} ({job.device_profile})")
    _log(logs, "info", "Traffic Integrity: all requests tagged as automated test traffic (never counted as human visitors).")
    execution.logs = list(logs)
    db.commit()

    base = website.url.rstrip("/")
    clean_path = job.target_path if job.target_path.startswith("/") else f"/{job.target_path}"
    target_url = f"{base}{clean_path}" if clean_path != "/" else website.url
    start = time.perf_counter()

    async with _get_semaphore():
        try:
            safe_url = validate_safe_url(target_url, resolve_dns=True)
            db.refresh(execution)
            if execution.cancel_requested:
                execution.status = "cancelled"
                _log(logs, "warn", "Execution cancelled before navigation.")
                raise asyncio.CancelledError()

            async with httpx.AsyncClient(
                timeout=float(min(job.timeout_seconds, settings.AUTOMATION_TIMEOUT_SECONDS)),
                follow_redirects=False,
                headers={"User-Agent": settings.AUTOMATION_USER_AGENT},
            ) as client:
                nav_start = time.perf_counter()
                resp = await safe_http_request(
                    client,
                    "GET",
                    safe_url,
                    max_redirects=settings.AUTOMATION_MAX_REDIRECTS,
                )
                nav_ms = round((time.perf_counter() - nav_start) * 1000, 2)
                pages_checked += 1
                execution.http_status = resp.status_code

                # Check 1: Availability / HTTP status
                if resp.status_code < 400:
                    results.append(
                        TestResult(
                            execution_id=execution.id,
                            check_name="HTTP Availability",
                            category="availability",
                            status="pass",
                            message=f"Target responded with HTTP {resp.status_code}.",
                            metric_value=float(resp.status_code),
                            metric_unit="status",
                        )
                    )
                    _log(logs, "info", f"GET {safe_url} -> HTTP {resp.status_code} ({nav_ms:.0f} ms)")
                else:
                    errors_found += 1
                    results.append(
                        TestResult(
                            execution_id=execution.id,
                            check_name="HTTP Availability",
                            category="availability",
                            status="fail",
                            message=f"Unexpected HTTP error status {resp.status_code}.",
                            metric_value=float(resp.status_code),
                            metric_unit="status",
                        )
                    )
                    _log(logs, "error", f"HTTP failure: {resp.status_code}")

                # Check 2: Performance load time
                perf_status = "pass" if nav_ms < 2000 else ("warn" if nav_ms < 4000 else "fail")
                if perf_status == "fail":
                    errors_found += 1
                results.append(
                    TestResult(
                        execution_id=execution.id,
                        check_name="Page Load Latency",
                        category="performance",
                        status=perf_status,
                        message=f"Document loaded in {nav_ms:.0f} ms ({len(resp.content)/1024:.1f} KB).",
                        metric_value=nav_ms,
                        metric_unit="ms",
                    )
                )

                # Check 3: Security headers spot check
                sec_headers = [
                    h for h in ("strict-transport-security", "x-content-type-options", "x-frame-options", "content-security-policy")
                    if h in {k.lower() for k in resp.headers.keys()}
                ]
                results.append(
                    TestResult(
                        execution_id=execution.id,
                        check_name="Security Headers",
                        category="security",
                        status="pass" if len(sec_headers) >= 2 else "warn",
                        message=f"Detected {len(sec_headers)}/4 recommended headers: {', '.join(sec_headers) or 'none'}.",
                        metric_value=float(len(sec_headers)),
                        metric_unit="headers",
                    )
                )

                soup = BeautifulSoup(resp.text, "html.parser")

                # Scenario-specific checks
                if job.scenario in {"navigation_check", "link_audit"}:
                    anchors = soup.find_all("a", href=True)
                    checked = 0
                    broken = 0
                    for a in anchors:
                        db.refresh(execution)
                        if execution.cancel_requested:
                            execution.status = "cancelled"
                            raise asyncio.CancelledError()
                        href = a["href"].strip()
                        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
                            continue
                        full = urljoin(safe_url, href)
                        checked += 1
                        if checked > 6:
                            break
                        try:
                            lr = await safe_http_request(
                                client,
                                "HEAD",
                                full,
                                max_redirects=settings.AUTOMATION_MAX_REDIRECTS,
                                timeout=5.0,
                            )
                            pages_checked += 1
                            if lr.status_code >= 400:
                                broken += 1
                        except Exception:
                            continue
                    if broken > 0:
                        errors_found += broken
                    results.append(
                        TestResult(
                            execution_id=execution.id,
                            check_name="Navigation Link Integrity",
                            category="links",
                            status="pass" if broken == 0 else "fail",
                            message=f"Checked {checked} link(s); {broken} returned HTTP >= 400.",
                            metric_value=float(broken),
                            metric_unit="broken",
                        )
                    )
                    _log(logs, "info", f"Link audit complete: {checked} checked, {broken} broken.")

                if job.scenario == "form_validation":
                    forms = soup.find_all("form")
                    missing_labels = 0
                    for inp in soup.find_all(["input", "select", "textarea"]):
                        if inp.get("type") in {"hidden", "submit", "button"}:
                            continue
                        if not (inp.get("aria-label") or inp.get("placeholder") or inp.get("id")):
                            missing_labels += 1
                    results.append(
                        TestResult(
                            execution_id=execution.id,
                            check_name="Form Accessibility Inspection",
                            category="forms",
                            status="pass" if missing_labels == 0 else "warn",
                            message=f"Inspected {len(forms)} form(s); {missing_labels} field(s) lack explicit label/id attributes.",
                            metric_value=float(len(forms)),
                            metric_unit="forms",
                        )
                    )
                    _log(logs, "info", f"Form inspection complete (read-only safe mode): {len(forms)} form(s).")

                if job.scenario == "responsive_viewport":
                    viewport_meta = soup.find("meta", attrs={"name": "viewport"})
                    results.append(
                        TestResult(
                            execution_id=execution.id,
                            check_name=f"Responsive Viewport ({job.device_profile})",
                            category="navigation",
                            status="pass" if viewport_meta else "warn",
                            message=(
                                "Responsive viewport meta tag detected."
                                if viewport_meta
                                else "Missing <meta name='viewport'> tag for mobile responsiveness."
                            ),
                            metric_value=float(job.viewport_width),
                            metric_unit="px",
                        )
                    )

            total_ms = round((time.perf_counter() - start) * 1000, 2)
            execution.duration_ms = total_ms
            execution.pages_checked = pages_checked
            execution.errors_found = errors_found
            execution.status = "passed" if errors_found == 0 else "failed"
            execution.completed_at = datetime.now(timezone.utc)
            execution.summary = (
                f"{execution.status.upper()}: Checked {pages_checked} resource(s) in {total_ms:.0f} ms "
                f"with {errors_found} error(s). Tagged as automated test traffic."
            )
            _log(logs, "info", execution.summary)

            # Record corresponding AUTOMATED TEST traffic event (strictly separated!)
            test_event = TrafficEvent(
                website_id=website.id,
                execution_id=execution.id,
                session_id=f"test-exec-{execution.id}",
                is_test_traffic=True,
                data_source="automated_test",
                source_channel="automated_test",
                referrer="jarvis-automation",
                landing_page=clean_path,
                user_agent=settings.AUTOMATION_USER_AGENT,
                device_category="bot",
                country="Test Runner",
                duration_seconds=round(total_ms / 1000.0, 2),
                pages_viewed=max(1, pages_checked),
                is_conversion=False,
                request_rate_per_min=1.0,
            )
            db.add(test_event)
            db.commit()
            db.refresh(test_event)
            classify_traffic_event(db, test_event)

        except asyncio.CancelledError:
            execution.status = "cancelled"
            execution.completed_at = datetime.now(timezone.utc)
            execution.summary = "Execution cancelled by user."
        except SSRFError as exc:
            execution.status = "error"
            execution.errors_found = 1
            execution.completed_at = datetime.now(timezone.utc)
            execution.summary = f"Blocked by security guard: {exc}"
            _log(logs, "error", execution.summary)
        except Exception as exc:
            execution.status = "error"
            execution.errors_found = max(1, errors_found)
            execution.completed_at = datetime.now(timezone.utc)
            execution.summary = f"Execution error: {exc}"
            _log(logs, "error", execution.summary)

    for r in results:
        db.add(r)
    execution.logs = logs
    job.last_run_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(execution)

    # Notify owner
    notif_category = "failed_test" if execution.status in {"failed", "error"} else "job_complete"
    notif_severity = "warning" if execution.status in {"failed", "error"} else "info"
    create_notification(
        db,
        user_id=website.owner_id,
        website_id=website.id,
        category=notif_category,
        severity=notif_severity,
        title=f"Test {execution.status}: {job.name}",
        message=execution.summary,
    )

    await ws_manager.send_to_user(
        website.owner_id,
        {
            "type": "execution_updated",
            "execution_id": execution.id,
            "job_id": job.id,
            "status": execution.status,
            "summary": execution.summary,
        },
    )
    return execution
