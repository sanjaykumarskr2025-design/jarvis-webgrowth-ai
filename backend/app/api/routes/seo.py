"""SEO Intelligence routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import User
from app.repositories.repos import SEORepository
from app.schemas.schemas import SEOAuditRequest, SEOReportResponse
from app.services.seo_service import run_seo_audit
from app.services.website_service import get_owned_website

router = APIRouter(prefix="/seo", tags=["SEO Intelligence"])


@router.post("/audit", response_model=SEOReportResponse)
async def audit_website(
    payload: SEOAuditRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    website = get_owned_website(db, payload.website_id, current_user.id, is_admin=is_admin(current_user))
    return await run_seo_audit(db, website=website, path=payload.path)


@router.get("/reports", response_model=List[SEOReportResponse])
def list_reports(
    website_id: Optional[int] = Query(None),
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return SEORepository(db).list_reports(
        current_user.id, website_id=website_id, is_admin=is_admin(current_user), limit=limit
    )
