"""Administration routes (admin role only): users, RBAC, audit logs."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models.entities import User
from app.repositories.repos import AuditRepository, UserRepository
from app.schemas.schemas import AdminRoleUpdate, AdminStatusUpdate, AuditLogResponse, UserResponse
from app.services.audit_service import record_audit_log
from app.services.auth_service import serialize_user

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/users", response_model=List[UserResponse])
def list_users(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    users = UserRepository(db).list_all()
    return [UserResponse(**serialize_user(u)) for u in users]


@router.patch("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: int,
    payload: AdminRoleUpdate,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    repo = UserRepository(db)
    target = repo.get_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    role = repo.get_role(payload.role_name)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found.")
    target.role_id = role.id
    db.commit()
    target = repo.get_by_id(user_id)
    record_audit_log(
        db,
        user_id=admin_user.id,
        action="admin.role_change",
        resource_type="user",
        resource_id=str(user_id),
        details={"new_role": payload.role_name},
    )
    return UserResponse(**serialize_user(target))


@router.patch("/users/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: int,
    payload: AdminStatusUpdate,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if user_id == admin_user.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Administrators cannot deactivate themselves.")
    repo = UserRepository(db)
    target = repo.get_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    target.is_active = payload.is_active
    db.commit()
    target = repo.get_by_id(user_id)
    record_audit_log(
        db,
        user_id=admin_user.id,
        action="admin.status_change",
        resource_type="user",
        resource_id=str(user_id),
        details={"is_active": payload.is_active},
    )
    return UserResponse(**serialize_user(target))


@router.get("/audit-logs", response_model=List[AuditLogResponse])
def audit_logs(
    limit: int = Query(100, ge=1, le=500),
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    return AuditRepository(db).list_recent(limit=limit)
