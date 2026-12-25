"""Analytics & dashboard aggregation service.

Strictly separates genuine visitor events (`is_test_traffic=False`) from
automated test events (`is_test_traffic=True`). Never fabricates unavailable data.
"""
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone
import io
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.models.entities import BrowserTestExecution, SEOReport, TrafficEvent, Website


def _user_website_ids(db: Session, user_id: int, website_id: Optional[int], is_admin: bool) -> List[int]:
    q = db.query(Website.id)
    if not is_admin:
        q = q.filter(Website.owner_id == user_id)
    if website_id is not None:
        q = q.filter(Website.id == website_id)
    return [row[0] for row in q.all()]


def get_dashboard_summary(db: Session, *, user_id: int, is_admin: bool = False) -> Dict[str, Any]:
    site_ids = _user_website_ids(db, user_id, None, is_admin)
    websites = db.query(Website).filter(Website.id.in_(site_ids)).all() if site_ids else []

    genuine = (
        db.query(TrafficEvent)
        .filter(TrafficEvent.website_id.in_(site_ids), TrafficEvent.is_test_traffic.is_(False))
        .all()
        if site_ids
        else []
    )
    test_count = (
        db.query(TrafficEvent)
        .filter(
            TrafficEvent.website_id.in_(site_ids),
            TrafficEvent.is_test_traffic.is_(True),
            TrafficEvent.data_source != "load_test",
        )
        .count()
        if site_ids
        else 0
    )
    load_test_count = (
        db.query(TrafficEvent)
        .filter(
            TrafficEvent.website_id.in_(site_ids),
            TrafficEvent.data_source == "load_test",
        )
        .count()
        if site_ids
        else 0
    )
    executions = (
        db.query(BrowserTestExecution)
        .filter(BrowserTestExecution.website_id.in_(site_ids))
        .order_by(BrowserTestExecution.created_at.desc())
        .limit(8)
        .all()
        if site_ids
        else []
    )
    latest_seo_reports = (
        db.query(SEOReport)
        .filter(SEOReport.website_id.in_(site_ids))
        .order_by(SEOReport.created_at.desc())
        .limit(5)
        .all()
        if site_ids
        else []
    )

    organic = sum(1 for e in genuine if e.source_channel == "organic")
    referral = sum(1 for e in genuine if e.source_channel == "referral")
    conversions = sum(1 for e in genuine if e.is_conversion)
    avg_resp = (
        round(
            sum(w.last_response_time_ms for w in websites if w.last_response_time_ms is not None)
            / max(1, sum(1 for w in websites if w.last_response_time_ms is not None)),
            1,
        )
        if any(w.last_response_time_ms is not None for w in websites)
        else None
    )
    avg_seo = (
        round(sum(r.overall_score for r in latest_seo_reports) / len(latest_seo_reports), 1)
        if latest_seo_reports
        else None
    )

    recommendations = []
    if not websites:
        recommendations.append("Add your first website to begin monitoring availability, SEO, and genuine traffic.")
    for w in websites:
        if not w.is_verified and not w.is_authorized_for_testing:
            recommendations.append(f"Verify ownership of {w.domain} to unlock authorized automated testing.")
        if w.status == "offline":
            recommendations.append(f"Investigate downtime on {w.domain} (currently offline).")
    for r in latest_seo_reports:
        if r.overall_score < 75 and r.recommendations:
            recommendations.append(f"{r.audited_url}: {r.recommendations[0].get('action')}")

    return {
        "metrics": {
            "total_websites": len(websites),
            "online_websites": sum(1 for w in websites if w.status == "online"),
            "total_genuine_visitors": len(genuine),
            "organic_traffic": organic,
            "referral_traffic": referral,
            "conversions": conversions,
            "conversion_rate": round((conversions / len(genuine)) * 100, 2) if genuine else 0.0,
            "avg_response_time_ms": avg_resp,
            "avg_seo_score": avg_seo,
            "automated_test_events": test_count,
            "load_test_events": load_test_count,
            "total_test_executions": len(executions),
        },
        "recent_executions": [
            {
                "id": ex.id,
                "job_id": ex.job_id,
                "website_id": ex.website_id,
                "status": ex.status,
                "duration_ms": ex.duration_ms,
                "is_test_traffic": True,
                "summary": ex.summary,
                "created_at": ex.created_at.isoformat(),
            }
            for ex in executions
        ],
        "recommendations": recommendations[:6],
        "data_integrity_note": "Measured genuine visitor metrics strictly exclude automated test traffic.",
    }


def get_analytics_report(
    db: Session,
    *,
    user_id: int,
    website_id: Optional[int] = None,
    days: int = 30,
    include_test_comparison: bool = False,
    is_admin: bool = False,
) -> Dict[str, Any]:
    site_ids = _user_website_ids(db, user_id, website_id, is_admin)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    genuine = (
        db.query(TrafficEvent)
        .options(joinedload(TrafficEvent.classification))
        .filter(
            TrafficEvent.website_id.in_(site_ids),
            TrafficEvent.is_test_traffic.is_(False),
            TrafficEvent.created_at >= cutoff,
        )
        .all()
        if site_ids
        else []
    )
    test_events = (
        db.query(TrafficEvent)
        .filter(
            TrafficEvent.website_id.in_(site_ids),
            TrafficEvent.is_test_traffic.is_(True),
            TrafficEvent.created_at >= cutoff,
        )
        .all()
        if (site_ids and include_test_comparison)
        else []
    )

    daily_genuine: Dict[str, int] = defaultdict(int)
    daily_conversions: Dict[str, int] = defaultdict(int)
    daily_test: Dict[str, int] = defaultdict(int)

    for e in genuine:
        day = e.created_at.strftime("%Y-%m-%d")
        daily_genuine[day] += 1
        if e.is_conversion:
            daily_conversions[day] += 1
    for e in test_events:
        daily_test[e.created_at.strftime("%Y-%m-%d")] += 1

    all_days = sorted(set(daily_genuine.keys()) | set(daily_test.keys()))
    trends = [
        {
            "date": d,
            "genuine_visitors": daily_genuine.get(d, 0),
            "conversions": daily_conversions.get(d, 0),
            "automated_test_events": daily_test.get(d, 0),
        }
        for d in all_days
    ]

    sources = Counter(e.source_channel for e in genuine)
    devices = Counter(e.device_category for e in genuine)
    countries = Counter(e.country or "Unknown" for e in genuine)
    pages = Counter(e.landing_page or "/" for e in genuine)
    classifications = Counter(
        e.classification.label for e in genuine if e.classification is not None
    )

    return {
        "period_days": days,
        "total_genuine_events": len(genuine),
        "total_conversions": sum(1 for e in genuine if e.is_conversion),
        "total_test_events_separated": len(test_events),
        "trends": trends,
        "source_breakdown": [{"name": k, "value": v} for k, v in sources.most_common()],
        "device_breakdown": [{"name": k, "value": v} for k, v in devices.most_common()],
        "country_breakdown": [{"name": k, "value": v} for k, v in countries.most_common(10)],
        "top_landing_pages": [{"page": k, "visits": v} for k, v in pages.most_common(10)],
        "classification_breakdown": [{"label": k, "count": v} for k, v in classifications.most_common()],
        "data_integrity_note": "Unavailable fields (e.g., country without geo headers) are reported as 'Unknown' and never fabricated.",
    }


def export_analytics_csv(db: Session, *, user_id: int, website_id: Optional[int], days: int, is_admin: bool) -> str:
    site_ids = _user_website_ids(db, user_id, website_id, is_admin)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    events = (
        db.query(TrafficEvent)
        .options(joinedload(TrafficEvent.classification))
        .filter(TrafficEvent.website_id.in_(site_ids), TrafficEvent.created_at >= cutoff)
        .order_by(TrafficEvent.created_at.desc())
        .all()
        if site_ids
        else []
    )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id", "website_id", "timestamp", "is_test_traffic", "data_source",
            "source_channel", "landing_page", "device_category", "country",
            "duration_seconds", "pages_viewed", "is_conversion", "classification_label",
            "confidence_score", "quality_score",
        ]
    )
    for e in events:
        writer.writerow(
            [
                e.id, e.website_id, e.created_at.isoformat(), e.is_test_traffic,
                e.data_source, e.source_channel, e.landing_page, e.device_category,
                e.country, e.duration_seconds, e.pages_viewed, e.is_conversion,
                e.classification.label if e.classification else "",
                e.classification.confidence_score if e.classification else "",
                e.classification.quality_score if e.classification else "",
            ]
        )
    return buf.getvalue()
