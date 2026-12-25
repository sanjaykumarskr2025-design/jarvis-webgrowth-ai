"""Authentication & user lifecycle service."""
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

import jwt
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_token_string,
    hash_password,
    sha256_hash,
    verify_password,
)
from app.db.seed import ensure_default_roles
from app.models.entities import PasswordResetToken, RefreshToken, User
from app.repositories.repos import UserRepository
from app.services.audit_service import record_audit_log


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "role": user.role.name if user.role else "user",
        "notification_preferences": user.notification_preferences or {},
        "ai_preferences": user.ai_preferences or {},
        "created_at": user.created_at,
    }


def _issue_tokens(db: Session, user: User) -> Tuple[str, str]:
    role_name = user.role.name if user.role else "user"
    access_token = create_access_token(str(user.id), role_name)
    refresh_token, expires_at = create_refresh_token(str(user.id))
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=sha256_hash(refresh_token),
            expires_at=expires_at,
        )
    )
    db.commit()
    return access_token, refresh_token


def register_user(
    db: Session, *, email: str, full_name: str, password: str, ip_address: Optional[str] = None
) -> Tuple[User, str, str]:
    roles = ensure_default_roles(db)
    repo = UserRepository(db)
    normalized_email = email.lower().strip()
    if repo.get_by_email(normalized_email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    # First registered user receives admin role for self-hosted bootstrap convenience.
    is_first_user = db.query(User).count() == 0
    settings = get_settings()
    if not is_first_user and not settings.ALLOW_PUBLIC_REGISTRATION:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Public registration is disabled in Personal Edition. Contact the owner/admin.",
        )
    role = roles["admin"] if is_first_user else roles["user"]

    user = User(
        email=normalized_email,
        full_name=full_name.strip(),
        hashed_password=hash_password(password),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user = repo.get_by_id(user.id)

    access_token, refresh_token = _issue_tokens(db, user)
    record_audit_log(
        db,
        user_id=user.id,
        action="auth.register",
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip_address,
        details={"role": role.name},
    )
    return user, access_token, refresh_token


def authenticate_user(
    db: Session, *, email: str, password: str, ip_address: Optional[str] = None
) -> Tuple[User, str, str]:
    repo = UserRepository(db)
    user = repo.get_by_email(email)
    if not user or not verify_password(password, user.hashed_password):
        record_audit_log(
            db,
            action="auth.login_failed",
            resource_type="user",
            ip_address=ip_address,
            details={"email": email.lower().strip()},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact an administrator.",
        )

    access_token, refresh_token = _issue_tokens(db, user)
    record_audit_log(
        db,
        user_id=user.id,
        action="auth.login",
        resource_type="user",
        resource_id=str(user.id),
        ip_address=ip_address,
    )
    return user, access_token, refresh_token


def refresh_user_tokens(db: Session, *, refresh_token: str) -> Tuple[User, str, str]:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    token_hash = sha256_hash(refresh_token)
    stored = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash, RefreshToken.revoked.is_(False))
        .first()
    )
    if not stored:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked or not found.",
        )

    expires_at = stored.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        stored.revoked = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
        )

    user = UserRepository(db).get_by_id(int(payload["sub"]))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )

    stored.revoked = True
    db.commit()
    new_access, new_refresh = _issue_tokens(db, user)
    return user, new_access, new_refresh


def revoke_refresh_token(db: Session, *, refresh_token: str, user_id: Optional[int] = None) -> None:
    token_hash = sha256_hash(refresh_token)
    stored = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()
    if stored:
        stored.revoked = True
        db.commit()
    if user_id:
        record_audit_log(db, user_id=user_id, action="auth.logout", resource_type="user", resource_id=str(user_id))


def create_password_reset_token(db: Session, *, email: str) -> Optional[str]:
    settings = get_settings()
    user = UserRepository(db).get_by_email(email)
    if not user:
        return None
    raw_token = generate_token_string(32)
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.RESET_TOKEN_EXPIRE_MINUTES)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=sha256_hash(raw_token),
            expires_at=expires,
        )
    )
    db.commit()
    record_audit_log(db, user_id=user.id, action="auth.forgot_password", resource_type="user", resource_id=str(user.id))
    return raw_token


def reset_password_with_token(db: Session, *, token: str, new_password: str) -> None:
    stored = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == sha256_hash(token), PasswordResetToken.used.is_(False))
        .first()
    )
    if not stored:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token.",
        )
    expires_at = stored.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired.",
        )

    user = db.query(User).filter(User.id == stored.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.hashed_password = hash_password(new_password)
    stored.used = True
    # Revoke all active refresh tokens on password reset
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id).update({"revoked": True})
    db.commit()
    record_audit_log(db, user_id=user.id, action="auth.password_reset", resource_type="user", resource_id=str(user.id))
