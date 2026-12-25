"""Dashboard summary route."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import User
from app.services.analytics_service import get_dashboard_summary

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary")
def dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_dashboard_summary(db, user_id=current_user.id, is_admin=is_admin(current_user))
