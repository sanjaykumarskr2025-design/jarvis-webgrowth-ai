"""Controlled Traffic Simulation / Load-Test Service (Personal Edition).

Strictly labeled `traffic_type='load_test'` and User-Agent tagged as
JARVIS-WebGrowth-TestBot/2.0. Never mixed with real visitor analytics.
"""
import asyncio
from collections import Counter
from datetime import datetime, timezone
import time
from typing import Any, Dict, List

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import SSRFError, safe_http_request, validate_safe_url
from app.models.entities import SimulationExperiment, TrafficEvent, Website
from app.services.notification_service import create_notification


def _log(logs: List[Dict[str, Any]], level: str, message: str) -> None:
    logs.append(
        {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "message": message,
        }
    )


async def run_simulation_experiment(
    db: Session,
    *,
    experiment: SimulationExperiment,
    website: Website,
) -> SimulationExperiment:
    if not (website.is_verified or website.is_authorized_for_testing):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Website must be verified or explicitly authorized before running simulations.",
        )

    settings = get_settings()
    max_sessions = min(experiment.virtual_session_count, settings.SIMULATION_MAX_SESSIONS)
    concurrency = max(1, min(experiment.concurrent_browsers, settings.SIMULATION_MAX_CONCURRENT))
    pages = experiment.page_sequence if experiment.page_sequence else ["/"]
    base = website.url.rstrip("/")

    logs: List[Dict[str, Any]] = []
    experiment.status = "running"
    experiment.control_state = "run"
    experiment.started_at = datetime.now(timezone.utc)
    _log(
        logs,
        "info",
        f"Starting controlled load_test experiment '{experiment.name}': "
        f"{max_sessions} sessions, concurrency={concurrency}, pages={len(pages)}.",
    )
    _log(logs, "info", "All requests explicitly labeled as automated load_test traffic.")
    experiment.logs = list(logs)
    db.commit()

    sem = asyncio.Semaphore(concurrency)
    latencies: List[float] = []
    status_counts: Counter[str] = Counter()
    total_requests = 0
    failed_requests = 0
    completed_sessions = 0
    start_time = time.perf_counter()

    # Cap per-run interval for responsive interactive execution while honoring request rate
    min_interval = max(0.05, 60.0 / max(1, experiment.request_rate_per_min))

    async with httpx.AsyncClient(
        timeout=15.0,
        follow_redirects=False,
        headers={"User-Agent": settings.AUTOMATION_USER_AGENT},
    ) as client:
        for idx in range(max_sessions):
            db.refresh(experiment)
            if experiment.control_state == "stop":
                experiment.status = "stopped"
                _log(logs, "warn", f"Simulation stopped by user at session {idx}/{max_sessions}.")
                break
            if experiment.control_state == "pause":
                experiment.status = "paused"
                _log(logs, "info", f"Simulation paused at session {idx}/{max_sessions}.")
                experiment.logs = list(logs)
                db.commit()
                return experiment

            async with sem:
                for page in pages:
                    clean_path = page if page.startswith("/") else f"/{page}"
                    url = f"{base}{clean_path}" if clean_path != "/" else website.url
                    experiment.current_page = url
                    t0 = time.perf_counter()
                    try:
                        validate_safe_url(url, resolve_dns=True)
                        resp = await safe_http_request(
                            client,
                            "GET",
                            url,
                            max_redirects=settings.AUTOMATION_MAX_REDIRECTS,
                        )
                        ms = round((time.perf_counter() - t0) * 1000, 2)
                        latencies.append(ms)
                        total_requests += 1
                        code_key = str(resp.status_code)
                        status_counts[code_key] += 1
                        if resp.status_code >= 400:
                            failed_requests += 1
                    except SSRFError as exc:
                        failed_requests += 1
                        total_requests += 1
                        status_counts["SSRF_BLOCKED"] += 1
                        _log(logs, "error", f"Blocked unsafe URL {url}: {exc}")
                    except Exception as exc:
                        failed_requests += 1
                        total_requests += 1
                        status_counts["ERROR"] += 1
                        _log(logs, "error", f"Request failed for {url}: {exc}")

                    await asyncio.sleep(min(min_interval, 0.25))

                completed_sessions += 1
                experiment.completed_sessions = completed_sessions
                experiment.total_requests = total_requests
                experiment.failed_requests = failed_requests
                db.commit()

            if (time.perf_counter() - start_time) >= max(5, experiment.test_duration_seconds):
                _log(logs, "info", f"Reached configured duration cap ({experiment.test_duration_seconds}s).")
                break

    elapsed = max(0.01, time.perf_counter() - start_time)
    experiment.completed_sessions = completed_sessions
    experiment.total_requests = total_requests
    experiment.failed_requests = failed_requests
    experiment.requests_per_second = round(total_requests / elapsed, 2)
    experiment.avg_response_time_ms = round(sum(latencies) / len(latencies), 2) if latencies else 0.0
    experiment.error_rate_percent = round((failed_requests / total_requests) * 100, 2) if total_requests else 0.0
    experiment.status_code_distribution = dict(status_counts)
    if experiment.status != "stopped":
        experiment.status = "completed"
    experiment.completed_at = datetime.now(timezone.utc)
    experiment.current_page = ""
    _log(
        logs,
        "info",
        f"Finished ({experiment.status}): {completed_sessions} sessions, {total_requests} reqs, "
        f"{experiment.requests_per_second} RPS, avg {experiment.avg_response_time_ms} ms, "
        f"errors {experiment.error_rate_percent}%.",
    )
    experiment.logs = list(logs)

    # Record isolated load_test summary event (STRICTLY is_test_traffic=True)
    db.add(
        TrafficEvent(
            website_id=website.id,
            session_id=f"loadtest-exp-{experiment.id}",
            is_test_traffic=True,
            data_source="load_test",
            source_channel="automated_test",
            referrer="jarvis-load-simulator",
            landing_page=pages[0] if pages else "/",
            user_agent=settings.AUTOMATION_USER_AGENT,
            device_category="bot",
            country="Load Test Runner",
            duration_seconds=round(elapsed, 2),
            pages_viewed=max(1, total_requests),
            is_conversion=False,
            request_rate_per_min=float(experiment.request_rate_per_min),
        )
    )
    db.commit()
    db.refresh(experiment)

    create_notification(
        db,
        user_id=website.owner_id,
        website_id=website.id,
        category="job_complete",
        severity="info" if experiment.error_rate_percent < 10 else "warning",
        title=f"Simulation {experiment.status}: {experiment.name}",
        message=(
            f"{completed_sessions} sessions, {total_requests} reqs, "
            f"avg {experiment.avg_response_time_ms} ms, error rate {experiment.error_rate_percent}%."
        ),
    )
    return experiment
