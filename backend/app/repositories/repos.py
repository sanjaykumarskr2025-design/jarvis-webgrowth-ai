"""Data access repositories encapsulating SQLAlchemy queries."""
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload

from app.models.entities import (
    AuditLog,
    BrowserTestExecution,
    BrowserTestJob,
    Notification,
    Role,
    SEOReport,
    TrafficEvent,
    User,
    Website,
)


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        return self.db.query(User).options(joinedload(User.role)).filter(User.id == user_id).first()

    def get_by_email(self, email: str) -> Optional[User]:
        return (
            self.db.query(User)
            .options(joinedload(User.role))
            .filter(User.email == email.lower().strip())
            .first()
        )

    def get_role(self, name: str) -> Optional[Role]:
        return self.db.query(Role).filter(Role.name == name).first()

    def list_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        return (
            self.db.query(User)
            .options(joinedload(User.role))
            .order_by(User.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )


class WebsiteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_for_user(self, website_id: int, user_id: int, is_admin: bool = False) -> Optional[Website]:
        query = self.db.query(Website).filter(Website.id == website_id)
        if not is_admin:
            query = query.filter(Website.owner_id == user_id)
        return query.first()

    def get_by_tracking_key(self, tracking_key: str) -> Optional[Website]:
        return self.db.query(Website).filter(Website.tracking_key == tracking_key).first()

    def list_for_user(self, user_id: int, is_admin: bool = False) -> List[Website]:
        query = self.db.query(Website)
        if not is_admin:
            query = query.filter(Website.owner_id == user_id)
        return query.order_by(Website.created_at.desc()).all()


class AutomationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_jobs_for_user(self, user_id: int, is_admin: bool = False) -> List[BrowserTestJob]:
        query = self.db.query(BrowserTestJob).join(Website)
        if not is_admin:
            query = query.filter(Website.owner_id == user_id)
        return query.options(joinedload(BrowserTestJob.website)).order_by(BrowserTestJob.created_at.desc()).all()

    def get_job(self, job_id: int, user_id: int, is_admin: bool = False) -> Optional[BrowserTestJob]:
        query = self.db.query(BrowserTestJob).join(Website).filter(BrowserTestJob.id == job_id)
        if not is_admin:
            query = query.filter(Website.owner_id == user_id)
        return query.options(joinedload(BrowserTestJob.website)).first()

    def list_executions(self, user_id: int, job_id: Optional[int] = None, is_admin: bool = False, limit: int = 50):
        query = (
            self.db.query(BrowserTestExecution)
            .join(Website, BrowserTestExecution.website_id == Website.id)
            .options(joinedload(BrowserTestExecution.results))
        )
        if not is_admin:
            query = query.filter(Website.owner_id == user_id)
        if job_id is not None:
            query = query.filter(BrowserTestExecution.job_id == job_id)
        return query.order_by(BrowserTestExecution.created_at.desc()).limit(limit).all()


class TrafficRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_events(
        self,
        user_id: int,
        website_id: Optional[int] = None,
        is_test_traffic: Optional[bool] = None,
        is_admin: bool = False,
        limit: int = 100,
    ) -> List[TrafficEvent]:
        query = (
            self.db.query(TrafficEvent)
            .join(Website)
            .options(joinedload(TrafficEvent.classification))
        )
        if not is_admin:
            query = query.filter(Website.owner_id == user_id)
        if website_id is not None:
            query = query.filter(TrafficEvent.website_id == website_id)
        if is_test_traffic is not None:
            query = query.filter(TrafficEvent.is_test_traffic == is_test_traffic)
        return query.order_by(TrafficEvent.created_at.desc()).limit(limit).all()


class SEORepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_reports(self, user_id: int, website_id: Optional[int] = None, is_admin: bool = False, limit: int = 30):
        query = self.db.query(SEOReport).join(Website)
        if not is_admin:
            query = query.filter(Website.owner_id == user_id)
        if website_id is not None:
            query = query.filter(SEOReport.website_id == website_id)
        return query.order_by(SEOReport.created_at.desc()).limit(limit).all()


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user_id: int, unread_only: bool = False, limit: int = 50) -> List[Notification]:
        query = self.db.query(Notification).filter(Notification.user_id == user_id)
        if unread_only:
            query = query.filter(Notification.is_read.is_(False))
        return query.order_by(Notification.created_at.desc()).limit(limit).all()


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_recent(self, limit: int = 100) -> List[AuditLog]:
        return self.db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
