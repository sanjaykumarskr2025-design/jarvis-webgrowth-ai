"""AI Growth Assistant service.

Supports:
1. Local Ollama LLM integration (OLLAMA_BASE_URL / OLLAMA_MODEL)
2. Optional OpenAI-compatible Cloud AI adapter (CLOUD_AI_BASE_URL / CLOUD_AI_API_KEY)
3. Honest analytics-grounded deterministic analyst when no external LLM is configured
"""
from typing import Dict, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import BrowserTestExecution, SEOReport, TrafficEvent, Website


def get_ai_status() -> Dict[str, object]:
    settings = get_settings()
    cloud_configured = bool(settings.CLOUD_AI_BASE_URL and settings.CLOUD_AI_API_KEY and settings.CLOUD_AI_MODEL)
    return {
        "ollama_base_url": settings.OLLAMA_BASE_URL,
        "ollama_model": settings.OLLAMA_MODEL,
        "cloud_configured": cloud_configured,
        "cloud_model": settings.CLOUD_AI_MODEL if cloud_configured else None,
        "local_analyst_available": True,
    }


def _build_context(db: Session, user_id: int, website_id: Optional[int]) -> str:
    q_sites = db.query(Website).filter(Website.owner_id == user_id)
    if website_id:
        q_sites = q_sites.filter(Website.id == website_id)
    sites = q_sites.all()
    if not sites:
        return "No websites are currently registered by this user."

    site_ids = [s.id for s in sites]
    genuine_events = (
        db.query(TrafficEvent)
        .filter(TrafficEvent.website_id.in_(site_ids), TrafficEvent.is_test_traffic.is_(False))
        .all()
    )
    test_events = (
        db.query(TrafficEvent)
        .filter(TrafficEvent.website_id.in_(site_ids), TrafficEvent.is_test_traffic.is_(True))
        .count()
    )
    conversions = sum(1 for e in genuine_events if e.is_conversion)
    latest_seo = (
        db.query(SEOReport)
        .filter(SEOReport.website_id.in_(site_ids))
        .order_by(SEOReport.created_at.desc())
        .first()
    )
    recent_tests = (
        db.query(BrowserTestExecution)
        .filter(BrowserTestExecution.website_id.in_(site_ids))
        .order_by(BrowserTestExecution.created_at.desc())
        .limit(5)
        .all()
    )

    channels: Dict[str, int] = {}
    for e in genuine_events:
        channels[e.source_channel] = channels.get(e.source_channel, 0) + 1

    lines = [
        f"Websites tracked: {len(sites)} ({', '.join(s.domain for s in sites)})",
        f"Genuine visitor events (excluding tests): {len(genuine_events)}",
        f"Tracked conversions: {conversions}",
        f"Channel breakdown: {channels or 'none yet'}",
        f"Automated test traffic events (isolated): {test_events}",
        f"Recent test executions: {[t.status for t in recent_tests] or 'none yet'}",
    ]
    if latest_seo:
        lines.append(
            f"Latest SEO audit ({latest_seo.audited_url}): score {latest_seo.overall_score}/100, "
            f"issues={len(latest_seo.issues or [])}, missing_alt={latest_seo.images_missing_alt}, "
            f"robots_txt={latest_seo.has_robots_txt}, sitemap_xml={latest_seo.has_sitemap_xml}"
        )
    else:
        lines.append("Latest SEO audit: none run yet.")
    return "\n".join(lines)


async def _call_ollama(prompt: str, context: str) -> Optional[str]:
    settings = get_settings()
    try:
        async with httpx.AsyncClient(timeout=float(settings.OLLAMA_TIMEOUT_SECONDS)) as client:
            resp = await client.post(
                f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "prompt": (
                        "You are JARVIS WebGrowth AI, a senior SEO, analytics, and genuine "
                        "website growth advisor. Never recommend fake traffic or ad fraud.\n\n"
                        f"LIVE METRICS CONTEXT:\n{context}\n\n"
                        f"USER QUESTION:\n{prompt}\n"
                    ),
                    "stream": False,
                },
            )
            if resp.status_code == 200:
                return resp.json().get("response")
    except Exception:
        return None
    return None


async def _call_cloud_ai(prompt: str, context: str) -> Optional[str]:
    settings = get_settings()
    if not (settings.CLOUD_AI_BASE_URL and settings.CLOUD_AI_API_KEY and settings.CLOUD_AI_MODEL):
        return None
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{settings.CLOUD_AI_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.CLOUD_AI_API_KEY}"},
                json={
                    "model": settings.CLOUD_AI_MODEL,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "You are JARVIS WebGrowth AI, an ethical website growth, SEO, "
                                "and testing assistant. Ground every insight in the provided metrics."
                            ),
                        },
                        {"role": "user", "content": f"Context:\n{context}\n\nQuestion:\n{prompt}"},
                    ],
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                return data["choices"][0]["message"]["content"]
    except Exception:
        return None
    return None


def _local_analyst_response(prompt: str, context: str) -> str:
    p = prompt.lower()
    header = (
        "**[Local Analytics Engine — Ollama/Cloud LLM not connected]**\n\n"
        "Here is an evidence-based analysis built strictly from your live database metrics:\n\n"
        f"```text\n{context}\n```\n\n"
    )
    if "seo" in p or "rank" in p or "keyword" in p:
        advice = (
            "### Recommended SEO Action Plan\n"
            "1. **Fix high-severity on-page issues first**: ensure a unique `<title>` (50–60 chars), meta description (120–160 chars), and single `<h1>`.\n"
            "2. **Technical foundations**: verify `/robots.txt` and `/sitemap.xml` are accessible and repair any broken links flagged in the SEO Intelligence module.\n"
            "3. **Content clustering**: publish focused landing pages targeting your top extracted keywords and link them internally.\n"
            "4. **Image accessibility & speed**: add descriptive `alt` text and compress hero media to reduce TTFB/load time."
        )
    elif "traffic" in p or "bot" in p or "visitor" in p:
        advice = (
            "### Traffic Authenticity & Growth Analysis\n"
            "- Automated test runs are strictly isolated (`is_test_traffic=True`) and never inflate genuine visitor totals.\n"
            "- Review any `suspicious_automated` or `possible_crawler` flags in **Traffic Intelligence** alongside their confidence scores and reasons.\n"
            "- Focus acquisition on genuine organic search, referral partnerships, and helpful social distribution rather than artificial visits."
        )
    elif "plan" in p or "market" in p or "growth" in p:
        advice = (
            "### 30-Day Genuine Growth Plan\n"
            "- **Week 1 (Technical Baseline)**: Run SEO audits and automated availability/navigation tests on all verified websites.\n"
            "- **Week 2 (On-Page & Content)**: Resolve top SEO recommendations and publish 2–3 search-intent guides.\n"
            "- **Week 3 (Distribution & Referrals)**: Share content across relevant communities, newsletters, and partner sites using clean UTM parameters.\n"
            "- **Week 4 (Conversion Review)**: Inspect top landing pages in **Analytics** and optimize calls-to-action on high-intent pages."
        )
    else:
        advice = (
            "### Next Recommended Steps\n"
            "- Add and verify your website ownership in **Websites**.\n"
            "- Run an **SEO Audit** to extract real technical issues and keywords.\n"
            "- Schedule an authorized **Browser Automation** check to catch downtime or broken links early.\n"
            "- To enable full generative LLM replies, run Ollama locally (`OLLAMA_BASE_URL`) or configure `CLOUD_AI_API_KEY` in `.env`."
        )
    return header + advice


async def generate_assistant_reply(
    db: Session,
    *,
    user_id: int,
    website_id: Optional[int],
    message: str,
    requested_provider: str = "auto",
) -> Tuple[str, str, str]:
    settings = get_settings()
    context = _build_context(db, user_id, website_id)

    if requested_provider in {"auto", "ollama"}:
        reply = await _call_ollama(message, context)
        if reply:
            return reply, "ollama", settings.OLLAMA_MODEL

    if requested_provider in {"auto", "cloud"}:
        reply = await _call_cloud_ai(message, context)
        if reply:
            return reply, "cloud", settings.CLOUD_AI_MODEL

    reply = _local_analyst_response(message, context)
    return reply, "local_analyst", "deterministic-metrics-v1"
