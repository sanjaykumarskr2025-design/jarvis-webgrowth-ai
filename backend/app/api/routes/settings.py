"""User settings routes (profile, password, AI/notification preferences)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.entities import User
from app.schemas.schemas import ChangePasswordRequest, UserProfileUpdate, UserResponse
from app.services.audit_service import record_audit_log
from app.services.auth_service import serialize_user

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.patch("/profile", response_model=UserResponse)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.notification_preferences is not None:
        merged = dict(current_user.notification_preferences or {})
        merged.update(payload.notification_preferences)
        current_user.notification_preferences = merged
    if payload.ai_preferences is not None:
        merged_ai = dict(current_user.ai_preferences or {})
        merged_ai.update(payload.ai_preferences)
        current_user.ai_preferences = merged_ai
    db.commit()
    db.refresh(current_user)
    record_audit_log(
        db,
        user_id=current_user.id,
        action="settings.profile_update",
        resource_type="user",
        resource_id=str(current_user.id),
    )
    return UserResponse(**serialize_user(current_user))


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    current_user.hashed_password = hash_password(payload.new_password)
    db.commit()
    record_audit_log(
        db,
        user_id=current_user.id,
        action="settings.password_change",
        resource_type="user",
        resource_id=str(current_user.id),
    )
    return {"message": "Password updated successfully."}
