"""Live Monitoring & Global Job Control routes (Personal Edition)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import BrowserTestExecution, SimulationExperiment, User, Website

router = APIRouter(prefix="/monitoring", tags=["Live Monitoring"])


@router.get("/status")
def live_status(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    site_q = db.query(Website.id)
    if not is_admin(current_user):
        site_q = site_q.filter(Website.owner_id == current_user.id)
    site_ids = [r[0] for r in site_q.all()]

    if not site_ids:
        return {
            "active_workers": 0,
            "running_browser_tests": 0,
            "running_simulations": 0,
            "recent_errors": 0,
            "browser_sessions": [],
            "simulations": [],
        }

    executions = (
        db.query(BrowserTestExecution)
        .filter(BrowserTestExecution.website_id.in_(site_ids))
        .order_by(BrowserTestExecution.created_at.desc())
        .limit(15)
        .all()
    )
    sims = (
        db.query(SimulationExperiment)
        .filter(SimulationExperiment.website_id.in_(site_ids))
        .order_by(SimulationExperiment.created_at.desc())
        .limit(15)
        .all()
    )

    running_tests = sum(1 for e in executions if e.status in {"queued", "running"})
    running_sims = sum(1 for s in sims if s.status in {"queued", "running"})
    recent_errors = sum(e.errors_found for e in executions) + sum(s.failed_requests for s in sims)

    return {
        "active_workers": running_tests + running_sims,
        "running_browser_tests": running_tests,
        "running_simulations": running_sims,
        "recent_errors": recent_errors,
        "browser_sessions": [
            {
                "id": e.id,
                "job_id": e.job_id,
                "website_id": e.website_id,
                "status": e.status,
                "engine": e.engine,
                "duration_ms": e.duration_ms,
                "pages_checked": e.pages_checked,
                "errors_found": e.errors_found,
                "summary": e.summary,
                "created_at": e.created_at.isoformat(),
            }
            for e in executions
        ],
        "simulations": [
            {
                "id": s.id,
                "name": s.name,
                "status": s.status,
                "current_page": s.current_page,
                "completed_sessions": s.completed_sessions,
                "virtual_session_count": s.virtual_session_count,
                "total_requests": s.total_requests,
                "failed_requests": s.failed_requests,
                "requests_per_second": s.requests_per_second,
                "avg_response_time_ms": s.avg_response_time_ms,
                "error_rate_percent": s.error_rate_percent,
                "control_state": s.control_state,
                "created_at": s.created_at.isoformat(),
            }
            for s in sims
        ],
    }


@router.post("/cancel-all")
def cancel_all_jobs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    site_q = db.query(Website.id)
    if not is_admin(current_user):
        site_q = site_q.filter(Website.owner_id == current_user.id)
    site_ids = [r[0] for r in site_q.all()]
    if not site_ids:
        return {"cancelled_tests": 0, "stopped_simulations": 0}

    tests_updated = (
        db.query(BrowserTestExecution)
        .filter(
            BrowserTestExecution.website_id.in_(site_ids),
            BrowserTestExecution.status.in_(["queued", "running"]),
        )
        .update({"cancel_requested": True, "status": "cancelled"}, synchronize_session=False)
    )
    sims_updated = (
        db.query(SimulationExperiment)
        .filter(
            SimulationExperiment.website_id.in_(site_ids),
            SimulationExperiment.status.in_(["queued", "running", "paused"]),
        )
        .update({"control_state": "stop", "status": "stopped"}, synchronize_session=False)
    )
    db.commit()
    return {"cancelled_tests": tests_updated, "stopped_simulations": sims_updated}
