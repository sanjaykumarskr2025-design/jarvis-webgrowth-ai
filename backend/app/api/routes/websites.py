"""Website management & verification routes."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import User, WebsiteVerification
from app.repositories.repos import WebsiteRepository
from app.schemas.schemas import (
    VerificationInitRequest,
    VerificationResponse,
    WebsiteCreate,
    WebsiteResponse,
    WebsiteUpdate,
)
from app.services.audit_service import record_audit_log
from app.services.website_service import (
    check_verification,
    create_website,
    get_owned_website,
    initiate_verification,
    ping_website_status,
    verification_instructions,
)

router = APIRouter(prefix="/websites", tags=["Websites"])


@router.get("", response_model=List[WebsiteResponse])
def list_websites(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return WebsiteRepository(db).list_for_user(current_user.id, is_admin=is_admin(current_user))


@router.post("", response_model=WebsiteResponse, status_code=status.HTTP_201_CREATED)
def add_website(
    payload: WebsiteCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ip = request.client.host if request.client else None
    return create_website(
        db,
        owner_id=current_user.id,
        name=payload.name,
        url=payload.url,
        description=payload.description,
        is_authorized_for_testing=payload.is_authorized_for_testing,
        ip_address=ip,
    )


@router.get("/{website_id}", response_model=WebsiteResponse)
def get_website(
    website_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return get_owned_website(db, website_id, current_user.id, is_admin=is_admin(current_user))


@router.patch("/{website_id}", response_model=WebsiteResponse)
def update_website(
    website_id: int,
    payload: WebsiteUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    website = get_owned_website(db, website_id, current_user.id, is_admin=is_admin(current_user))
    if payload.name is not None:
        website.name = payload.name.strip()
    if payload.description is not None:
        website.description = payload.description.strip()
    if payload.is_authorized_for_testing is not None:
        website.is_authorized_for_testing = payload.is_authorized_for_testing
    db.commit()
    db.refresh(website)
    return website


@router.delete("/{website_id}")
def delete_website(
    website_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    website = get_owned_website(db, website_id, current_user.id, is_admin=is_admin(current_user))
    domain = website.domain
    db.delete(website)
    db.commit()
    record_audit_log(
        db,
        user_id=current_user.id,
        action="website.delete",
        resource_type="website",
        resource_id=str(website_id),
        details={"domain": domain},
    )
    return {"message": f"Website '{domain}' deleted."}


@router.post("/{website_id}/check-status", response_model=WebsiteResponse)
async def check_status(
    website_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    website = get_owned_website(db, website_id, current_user.id, is_admin=is_admin(current_user))
    return await ping_website_status(db, website=website)


@router.post("/{website_id}/verify/init", response_model=VerificationResponse)
def init_verify(
    website_id: int,
    payload: VerificationInitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    website = get_owned_website(db, website_id, current_user.id, is_admin=is_admin(current_user))
    ver = initiate_verification(db, website=website, method=payload.method)
    return VerificationResponse(
        id=ver.id,
        website_id=ver.website_id,
        method=ver.method,
        token=ver.token,
        verified=ver.verified,
        verified_at=ver.verified_at,
        last_error=ver.last_error,
        instructions=verification_instructions(ver.method, website.domain, ver.token),
    )


@router.post("/{website_id}/verify/{verification_id}/check", response_model=VerificationResponse)
async def verify_now(
    website_id: int,
    verification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    website = get_owned_website(db, website_id, current_user.id, is_admin=is_admin(current_user))
    ver = (
        db.query(WebsiteVerification)
        .filter(WebsiteVerification.id == verification_id, WebsiteVerification.website_id == website.id)
        .first()
    )
    if not ver:
        raise HTTPException(status_code=404, detail="Verification challenge not found.")
    ver = await check_verification(db, website=website, verification=ver)
    return VerificationResponse(
        id=ver.id,
        website_id=ver.website_id,
        method=ver.method,
        token=ver.token,
        verified=ver.verified,
        verified_at=ver.verified_at,
        last_error=ver.last_error,
        instructions=verification_instructions(ver.method, website.domain, ver.token),
    )
