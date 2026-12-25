"""Traffic intelligence & explainable classification engine.

Uses scikit-learn IsolationForest (when sufficient event history exists) combined
with transparent rule-based signals. Never claims definitive proof of human/bot.
"""
from typing import List, Tuple
import numpy as np
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session

from app.models.entities import TrafficClassification, TrafficEvent, Website
from app.services.notification_service import create_notification

KNOWN_BOT_MARKERS = (
    "bot", "crawler", "spider", "scraper", "headless", "curl/", "wget/",
    "python-requests", "httpx/", "playwright", "selenium", "phantomjs",
    "jarvis-webgrowth-testbot",
)


def classify_traffic_event(
    db: Session, event: TrafficEvent
) -> TrafficClassification:
    reasons: List[str] = []
    ua = (event.user_agent or "").lower()

    # 1. Explicit automated test traffic is ALWAYS separated and labeled honestly.
    if event.is_test_traffic or "jarvis-webgrowth-testbot" in ua:
        label = "known_test_bot"
        confidence = 0.99
        quality = 0.0
        is_anomaly = False
        reasons.append("Event originates from JARVIS authorized automated testing worker.")
        reasons.append("Strictly excluded from genuine human visitor analytics.")
    else:
        bot_score = 0.0
        if any(m in ua for m in KNOWN_BOT_MARKERS):
            bot_score += 0.55
            reasons.append("User-Agent contains crawler or automation library identifier.")
        if event.request_rate_per_min >= 60:
            bot_score += 0.35
            reasons.append(f"High request rate detected ({event.request_rate_per_min:.1f} req/min).")
        elif event.request_rate_per_min >= 25:
            bot_score += 0.18
            reasons.append(f"Elevated request rate ({event.request_rate_per_min:.1f} req/min).")

        if event.duration_seconds <= 1.0 and event.pages_viewed >= 3:
            bot_score += 0.25
            reasons.append("Multiple page views recorded in under 1 second.")
        elif event.duration_seconds >= 30 and event.pages_viewed >= 2:
            bot_score -= 0.15
            reasons.append("Sustained session duration with multi-page navigation.")

        if event.is_conversion:
            bot_score -= 0.15
            reasons.append("Session triggered a tracked conversion event.")

        if not ua:
            bot_score += 0.15
            reasons.append("Missing User-Agent header.")

        # 2. Statistical anomaly detection with IsolationForest when >= 12 non-test events exist
        is_anomaly = False
        history = (
            db.query(TrafficEvent)
            .filter(
                TrafficEvent.website_id == event.website_id,
                TrafficEvent.is_test_traffic.is_(False),
            )
            .order_by(TrafficEvent.created_at.desc())
            .limit(200)
            .all()
        )
        if len(history) >= 12:
            X = np.array(
                [
                    [
                        float(e.request_rate_per_min),
                        float(e.duration_seconds),
                        float(e.pages_viewed),
                    ]
                    for e in history
                ],
                dtype=float,
            )
            model = IsolationForest(contamination=0.1, random_state=42, n_estimators=50)
            model.fit(X)
            sample = np.array(
                [[float(event.request_rate_per_min), float(event.duration_seconds), float(event.pages_viewed)]],
                dtype=float,
            )
            pred = int(model.predict(sample)[0])
            if pred == -1:
                is_anomaly = True
                bot_score += 0.15
                reasons.append("Statistical outlier relative to recent website traffic baseline (IsolationForest).")

        # Final probabilistic label — never claims definitive proof.
        bot_score = max(0.0, min(0.98, bot_score))
        if bot_score >= 0.65:
            label = "suspicious_automated"
            confidence = round(0.55 + bot_score * 0.4, 2)
        elif bot_score >= 0.35:
            label = "possible_crawler"
            confidence = round(0.45 + bot_score * 0.35, 2)
        else:
            label = "likely_human"
            confidence = round(max(0.55, 0.92 - bot_score), 2)
            if not reasons:
                reasons.append("Request rate, User-Agent, and engagement fall within typical browsing patterns.")

        # Session quality score (0-100)
        quality = 25.0
        quality += min(35.0, event.duration_seconds / 6.0)
        quality += min(25.0, event.pages_viewed * 6.0)
        if event.is_conversion:
            quality += 15.0
        quality -= bot_score * 50.0
        quality = round(max(0.0, min(100.0, quality)), 1)

    classification = TrafficClassification(
        traffic_event_id=event.id,
        label=label,
        confidence_score=min(0.99, max(0.01, confidence)),
        quality_score=quality,
        is_anomaly=is_anomaly,
        model_version="hybrid-isolationforest-v1",
        reasons=reasons,
    )
    db.add(classification)
    db.commit()
    db.refresh(classification)

    if is_anomaly and not event.is_test_traffic:
        website = db.query(Website).filter(Website.id == event.website_id).first()
        if website:
            create_notification(
                db,
                user_id=website.owner_id,
                website_id=website.id,
                category="traffic_spike",
                severity="warning",
                title=f"Unusual traffic pattern on {website.domain}",
                message=(
                    f"Detected {label.replace('_', ' ')} anomaly "
                    f"(confidence {int(classification.confidence_score * 100)}%, "
                    f"rate {event.request_rate_per_min:.1f}/min). Review in Traffic Intelligence."
                ),
            )
    return classification


def ingest_traffic_event(db: Session, *, website: Website, payload: dict) -> Tuple[TrafficEvent, TrafficClassification]:
    ua = payload.get("user_agent", "")
    is_test = "jarvis-webgrowth-testbot" in ua.lower()
    event = TrafficEvent(
        website_id=website.id,
        session_id=payload["session_id"],
        is_test_traffic=is_test,
        data_source="automated_test" if is_test else "tracker",
        source_channel="automated_test" if is_test else payload["source_channel"],
        referrer=payload.get("referrer", ""),
        landing_page=payload.get("landing_page", "/"),
        user_agent=ua,
        device_category="bot" if is_test else payload.get("device_category", "unknown"),
        country=payload.get("country", "Unknown") or "Unknown",
        duration_seconds=payload.get("duration_seconds", 0.0),
        pages_viewed=payload.get("pages_viewed", 1),
        is_conversion=payload.get("is_conversion", False),
        conversion_event=payload.get("conversion_event"),
        request_rate_per_min=payload.get("request_rate_per_min", 1.0),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    classification = classify_traffic_event(db, event)
    return event, classification
