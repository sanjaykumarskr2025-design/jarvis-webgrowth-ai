"""Browser automation routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import BrowserTestExecution, BrowserTestJob, User, Website
from app.repositories.repos import AutomationRepository
from app.schemas.schemas import BrowserTestJobCreate, BrowserTestJobResponse, ExecutionResponse
from app.services.automation_service import execute_test_job
from app.services.website_service import get_owned_website

router = APIRouter(prefix="/automation", tags=["Browser Automation"])


def _serialize_job(job: BrowserTestJob) -> BrowserTestJobResponse:
    return BrowserTestJobResponse(
        id=job.id,
        website_id=job.website_id,
        website_name=job.website.name if job.website else "",
        website_domain=job.website.domain if job.website else "",
        name=job.name,
        target_path=job.target_path,
        scenario=job.scenario,
        viewport_width=job.viewport_width,
        viewport_height=job.viewport_height,
        device_profile=job.device_profile,
        schedule_cron=job.schedule_cron,
        timeout_seconds=job.timeout_seconds,
        is_active=job.is_active,
        last_run_at=job.last_run_at,
        created_at=job.created_at,
    )


@router.get("/jobs", response_model=List[BrowserTestJobResponse])
def list_jobs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = AutomationRepository(db).list_jobs_for_user(current_user.id, is_admin=is_admin(current_user))
    return [_serialize_job(j) for j in jobs]


@router.post("/jobs", response_model=BrowserTestJobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: BrowserTestJobCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    website = get_owned_website(db, payload.website_id, current_user.id, is_admin=is_admin(current_user))
    if not (website.is_verified or website.is_authorized_for_testing):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Website must be verified or explicitly authorized for testing.",
        )

    job = BrowserTestJob(
        website_id=website.id,
        created_by_id=current_user.id,
        name=payload.name.strip(),
        target_path=payload.target_path.strip() or "/",
        scenario=payload.scenario,
        viewport_width=payload.viewport_width,
        viewport_height=payload.viewport_height,
        device_profile=payload.device_profile,
        schedule_cron=payload.schedule_cron,
        timeout_seconds=payload.timeout_seconds,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    job = AutomationRepository(db).get_job(job.id, current_user.id, is_admin=True)
    return _serialize_job(job)


@router.post("/jobs/{job_id}/run", response_model=ExecutionResponse)
async def run_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = AutomationRepository(db).get_job(job_id, current_user.id, is_admin=is_admin(current_user))
    if not job:
        raise HTTPException(status_code=404, detail="Test job not found.")
    website = db.query(Website).filter(Website.id == job.website_id).first()

    execution = BrowserTestExecution(
        job_id=job.id,
        website_id=website.id,
        status="queued",
        is_test_traffic=True,
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)

    execution = await execute_test_job(db, job=job, website=website, execution=execution)
    return execution


@router.delete("/jobs/{job_id}")
def delete_job(
    job_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = AutomationRepository(db).get_job(job_id, current_user.id, is_admin=is_admin(current_user))
    if not job:
        raise HTTPException(status_code=404, detail="Test job not found.")
    db.delete(job)
    db.commit()
    return {"message": "Test job deleted."}


@router.get("/executions", response_model=List[ExecutionResponse])
def list_executions(
    job_id: Optional[int] = Query(None),
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return AutomationRepository(db).list_executions(
        current_user.id, job_id=job_id, is_admin=is_admin(current_user), limit=limit
    )


@router.post("/executions/{execution_id}/cancel")
def cancel_execution(
    execution_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    execution = (
        db.query(BrowserTestExecution)
        .join(Website, BrowserTestExecution.website_id == Website.id)
        .filter(BrowserTestExecution.id == execution_id)
        .first()
    )
    if not execution or (
        not is_admin(current_user)
        and db.query(Website).filter(Website.id == execution.website_id, Website.owner_id == current_user.id).first()
        is None
    ):
        raise HTTPException(status_code=404, detail="Execution not found.")
    execution.cancel_requested = True
    if execution.status == "queued":
        execution.status = "cancelled"
    db.commit()
    return {"message": "Cancellation requested.", "status": execution.status}
