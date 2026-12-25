"""Notification service for alerts (downtime, failed tests, SEO, traffic spikes)."""
from typing import Optional
from sqlalchemy.orm import Session

from app.models.entities import Notification, User


def create_notification(
    db: Session,
    *,
    user_id: int,
    category: str,
    title: str,
    message: str,
    severity: str = "info",
    website_id: Optional[int] = None,
) -> Optional[Notification]:
    user = db.query(User).filter(User.id == user_id).first()
    if user and isinstance(user.notification_preferences, dict):
        pref_map = {
            "downtime": "downtime_alerts",
            "failed_test": "failed_test_alerts",
            "seo_issue": "seo_alerts",
            "traffic_spike": "traffic_spike_alerts",
            "job_complete": "job_completion_alerts",
        }
        pref_key = pref_map.get(category)
        if pref_key and user.notification_preferences.get(pref_key) is False:
            return None

    notif = Notification(
        user_id=user_id,
        website_id=website_id,
        category=category,
        severity=severity,
        title=title[:200],
        message=message,
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif
