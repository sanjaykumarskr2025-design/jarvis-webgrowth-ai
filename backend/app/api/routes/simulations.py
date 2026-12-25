"""Controlled Traffic Simulation & Load-Test routes (Personal Edition)."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import SimulationExperiment, User, Website
from app.services.simulation_service import run_simulation_experiment
from app.services.website_service import get_owned_website

router = APIRouter(prefix="/simulations", tags=["Traffic Simulation"])


class SimulationCreate(BaseModel):
    website_id: int
    name: str = Field(..., min_length=2, max_length=160)
    virtual_session_count: int = Field(5, ge=1, le=50)
    concurrent_browsers: int = Field(2, ge=1, le=5)
    test_duration_seconds: int = Field(15, ge=5, le=120)
    request_rate_per_min: int = Field(30, ge=1, le=60)
    ramp_up_seconds: int = Field(2, ge=0, le=30)
    cooldown_seconds: int = Field(2, ge=0, le=30)
    page_sequence: List[str] = Field(default_factory=lambda: ["/"])


def _serialize(exp: SimulationExperiment) -> dict:
    return {
        "id": exp.id,
        "website_id": exp.website_id,
        "name": exp.name,
        "status": exp.status,
        "traffic_type": exp.traffic_type,
        "virtual_session_count": exp.virtual_session_count,
        "concurrent_browsers": exp.concurrent_browsers,
        "test_duration_seconds": exp.test_duration_seconds,
        "request_rate_per_min": exp.request_rate_per_min,
        "ramp_up_seconds": exp.ramp_up_seconds,
        "cooldown_seconds": exp.cooldown_seconds,
        "page_sequence": exp.page_sequence or ["/"],
        "completed_sessions": exp.completed_sessions,
        "total_requests": exp.total_requests,
        "failed_requests": exp.failed_requests,
        "requests_per_second": exp.requests_per_second,
        "avg_response_time_ms": exp.avg_response_time_ms,
        "error_rate_percent": exp.error_rate_percent,
        "status_code_distribution": exp.status_code_distribution or {},
        "current_page": exp.current_page,
        "logs": exp.logs or [],
        "control_state": exp.control_state,
        "started_at": exp.started_at.isoformat() if exp.started_at else None,
        "completed_at": exp.completed_at.isoformat() if exp.completed_at else None,
        "created_at": exp.created_at.isoformat() if exp.created_at else None,
    }


def _get_owned_exp(db: Session, exp_id: int, user: User) -> SimulationExperiment:
    q = db.query(SimulationExperiment).join(Website, SimulationExperiment.website_id == Website.id).filter(
        SimulationExperiment.id == exp_id
    )
    if not is_admin(user):
        q = q.filter(Website.owner_id == user.id)
    exp = q.first()
    if not exp:
        raise HTTPException(status_code=404, detail="Simulation experiment not found.")
    return exp


@router.get("/limits")
def simulation_limits(_user: User = Depends(get_current_user)):
    s = get_settings()
    return {
        "max_sessions": s.SIMULATION_MAX_SESSIONS,
        "max_concurrent": s.SIMULATION_MAX_CONCURRENT,
        "max_rps": s.SIMULATION_MAX_RPS,
        "allow_public_registration": s.ALLOW_PUBLIC_REGISTRATION,
    }


@router.get("")
def list_simulations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(SimulationExperiment).join(Website, SimulationExperiment.website_id == Website.id)
    if not is_admin(current_user):
        q = q.filter(Website.owner_id == current_user.id)
    return [_serialize(e) for e in q.order_by(SimulationExperiment.created_at.desc()).limit(50).all()]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_simulation(
    payload: SimulationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    website = get_owned_website(db, payload.website_id, current_user.id, is_admin=is_admin(current_user))
    if not (website.is_verified or website.is_authorized_for_testing):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Website must be verified or explicitly authorized for testing.",
        )

    exp = SimulationExperiment(
        website_id=website.id,
        created_by_id=current_user.id,
        name=payload.name.strip(),
        traffic_type="load_test",
        virtual_session_count=payload.virtual_session_count,
        concurrent_browsers=payload.concurrent_browsers,
        test_duration_seconds=payload.test_duration_seconds,
        request_rate_per_min=payload.request_rate_per_min,
        ramp_up_seconds=payload.ramp_up_seconds,
        cooldown_seconds=payload.cooldown_seconds,
        page_sequence=[p.strip() or "/" for p in payload.page_sequence[:10]] or ["/"],
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return _serialize(exp)


@router.post("/{exp_id}/run")
async def run_simulation(
    exp_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exp = _get_owned_exp(db, exp_id, current_user)
    website = db.query(Website).filter(Website.id == exp.website_id).first()
    exp = await run_simulation_experiment(db, experiment=exp, website=website)
    return _serialize(exp)


@router.post("/{exp_id}/control")
def control_simulation(
    exp_id: int,
    action: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if action not in {"run", "pause", "stop"}:
        raise HTTPException(status_code=400, detail="Action must be one of: run, pause, stop.")
    exp = _get_owned_exp(db, exp_id, current_user)
    exp.control_state = action
    if action == "stop" and exp.status in {"queued", "paused"}:
        exp.status = "stopped"
    elif action == "pause" and exp.status == "running":
        exp.status = "paused"
    elif action == "run" and exp.status == "paused":
        exp.status = "queued"
    db.commit()
    return _serialize(exp)


@router.delete("/{exp_id}")
def delete_simulation(
    exp_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exp = _get_owned_exp(db, exp_id, current_user)
    db.delete(exp)
    db.commit()
    return {"message": "Simulation experiment deleted."}
