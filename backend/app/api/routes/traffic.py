"""Traffic intelligence routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, is_admin
from app.db.session import get_db
from app.models.entities import User
from app.repositories.repos import TrafficRepository, WebsiteRepository
from app.schemas.schemas import TrafficEventResponse, TrafficIngestRequest
from app.services.traffic_service import ingest_traffic_event

router = APIRouter(prefix="/traffic", tags=["Traffic Intelligence"])


@router.post("/ingest", status_code=status.HTTP_201_CREATED)
def ingest_event(payload: TrafficIngestRequest, db: Session = Depends(get_db)):
    website = WebsiteRepository(db).get_by_tracking_key(payload.tracking_key)
    if not website:
        raise HTTPException(status_code=404, detail="Invalid tracking key.")
    event, classification = ingest_traffic_event(db, website=website, payload=payload.model_dump())
    return {
        "event_id": event.id,
        "is_test_traffic": event.is_test_traffic,
        "classification": {
            "label": classification.label,
            "confidence_score": classification.confidence_score,
            "quality_score": classification.quality_score,
            "is_anomaly": classification.is_anomaly,
            "reasons": classification.reasons,
        },
        "disclaimer": "Classifications are probabilistic indicators and not definitive proof of human or bot origin.",
    }


@router.get("/events", response_model=List[TrafficEventResponse])
def list_events(
    website_id: Optional[int] = Query(None),
    is_test_traffic: Optional[bool] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return TrafficRepository(db).list_events(
        current_user.id,
        website_id=website_id,
        is_test_traffic=is_test_traffic,
        is_admin=is_admin(current_user),
        limit=limit,
    )


@router.get("/summary")
def traffic_summary(
    website_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    repo = TrafficRepository(db)
    admin = is_admin(current_user)
    genuine = repo.list_events(current_user.id, website_id=website_id, is_test_traffic=False, is_admin=admin, limit=500)
    test_events = repo.list_events(current_user.id, website_id=website_id, is_test_traffic=True, is_admin=admin, limit=500)

    labels = {"likely_human": 0, "possible_crawler": 0, "suspicious_automated": 0, "known_test_bot": len(test_events)}
    anomalies = 0
    avg_quality_vals = []
    for e in genuine:
        if e.classification:
            labels[e.classification.label] = labels.get(e.classification.label, 0) + 1
            if e.classification.is_anomaly:
                anomalies += 1
            avg_quality_vals.append(e.classification.quality_score)

    return {
        "genuine_events_analyzed": len(genuine),
        "automated_test_events_separated": len(test_events),
        "classification_counts": labels,
        "anomalies_detected": anomalies,
        "avg_session_quality": round(sum(avg_quality_vals) / len(avg_quality_vals), 1) if avg_quality_vals else None,
        "disclaimer": "Classifications are probabilistic indicators and never definitive proof of human or bot origin.",
    }
