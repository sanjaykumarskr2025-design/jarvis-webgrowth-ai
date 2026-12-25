"""Analytics and report export routes."""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import User
from app.services.analytics_service import export_analytics_csv, get_analytics_report

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/report")
def analytics_report(
    website_id: Optional[int] = Query(None),
    days: int = Query(30, ge=1, le=365),
    include_test_comparison: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_analytics_report(
        db,
        user_id=current_user.id,
        website_id=website_id,
        days=days,
        include_test_comparison=include_test_comparison,
        is_admin=is_admin(current_user),
    )


@router.get("/export/csv")
def export_csv(
    website_id: Optional[int] = Query(None),
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    csv_data = export_analytics_csv(
        db, user_id=current_user.id, website_id=website_id, days=days, is_admin=is_admin(current_user)
    )
    return PlainTextResponse(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="jarvis-webgrowth-analytics.csv"'},
    )
