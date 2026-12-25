"""Authentication routes."""
from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.db.session import get_db
from app.models.entities import User
from app.schemas.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    authenticate_user,
    create_password_reset_token,
    refresh_user_tokens,
    register_user,
    reset_password_with_token,
    revoke_refresh_token,
    serialize_user,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    user, access, refresh = register_user(
        db,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
        ip_address=ip,
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserResponse(**serialize_user(user)),
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    user, access, refresh = authenticate_user(
        db,
        email=payload.email,
        password=payload.password,
        ip_address=ip,
    )
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        user=UserResponse(**serialize_user(user)),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    user, access, new_refresh = refresh_user_tokens(db, refresh_token=payload.refresh_token)
    return TokenResponse(
        access_token=access,
        refresh_token=new_refresh,
        user=UserResponse(**serialize_user(user)),
    )


@router.post("/logout")
def logout(
    payload: RefreshRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    revoke_refresh_token(db, refresh_token=payload.refresh_token, user_id=current_user.id)
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return UserResponse(**serialize_user(current_user))


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    raw_token = create_password_reset_token(db, email=payload.email)
    # Never leak whether an account exists in production.
    resp = {
        "message": "If an account exists for that email, a password reset link has been generated."
    }
    if not settings.is_production and raw_token:
        resp["dev_reset_token"] = raw_token
    return resp


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    reset_password_with_token(db, token=payload.token, new_password=payload.new_password)
    return {"message": "Password has been reset successfully. Please sign in again."}
