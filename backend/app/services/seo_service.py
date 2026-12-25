"""SEO Intelligence service performing real HTML/HTTP audits."""
from collections import Counter
import re
import time
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import SSRFError, safe_http_request, validate_safe_url
from app.models.entities import SEOReport, Website
from app.services.notification_service import create_notification

STOP_WORDS = {
    "the", "and", "for", "that", "this", "with", "from", "your", "have", "more",
    "will", "about", "what", "when", "where", "which", "their", "there", "been",
    "were", "they", "into", "also", "some", "than", "then", "them", "only", "over",
    "such", "make", "like", "just", "most", "very", "here", "does", "using", "http",
    "https", "www", "com", "org", "net", "page", "site", "home",
}


async def run_seo_audit(db: Session, *, website: Website, path: str = "/") -> SEOReport:
    settings = get_settings()
    base = website.url.rstrip("/")
    clean_path = path if path.startswith("/") else f"/{path}"
    target_url = f"{base}{clean_path}" if clean_path != "/" else website.url

    try:
        safe_url = validate_safe_url(target_url, resolve_dns=True)
    except SSRFError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    headers = {"User-Agent": settings.AUTOMATION_USER_AGENT}
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(
            timeout=15.0,
            follow_redirects=False,
            headers=headers,
        ) as client:
            resp = await safe_http_request(
                client,
                "GET",
                safe_url,
                max_redirects=settings.AUTOMATION_MAX_REDIRECTS,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            html = resp.text
            size_kb = round(len(resp.content) / 1024, 2)

            # Check robots.txt & sitemap.xml
            origin = f"{urlparse(safe_url).scheme}://{urlparse(safe_url).netloc}"
            has_robots = False
            has_sitemap = False
            try:
                r_resp = await client.get(f"{origin}/robots.txt", timeout=6.0)
                has_robots = r_resp.status_code == 200 and len(r_resp.text.strip()) > 0
            except Exception:
                pass
            try:
                s_resp = await client.get(f"{origin}/sitemap.xml", timeout=6.0)
                has_sitemap = s_resp.status_code == 200 and ("<urlset" in s_resp.text or "<sitemapindex" in s_resp.text)
            except Exception:
                pass

            soup = BeautifulSoup(html, "html.parser")
            title_tag = soup.find("title")
            title = title_tag.get_text(strip=True) if title_tag else ""
            title_len = len(title)

            meta_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
            meta_desc = meta_tag.get("content", "").strip() if meta_tag else ""
            meta_len = len(meta_desc)

            headings_summary = {f"h{i}": len(soup.find_all(f"h{i}")) for i in range(1, 7)}
            images = soup.find_all("img")
            images_missing_alt = sum(1 for img in images if not (img.get("alt") or "").strip())

            # Sample up to 8 links to check for broken links without overloading target
            anchors = soup.find_all("a", href=True)
            total_links = len(anchors)
            broken_links = []
            checked_urls = set()
            for a in anchors:
                href = a["href"].strip()
                if href.startswith(("#", "mailto:", "tel:", "javascript:")):
                    continue
                full = urljoin(safe_url, href)
                if full in checked_urls:
                    continue
                checked_urls.add(full)
                if len(checked_urls) > 8:
                    break
                try:
                    lr = await safe_http_request(
                        client, "HEAD", full, max_redirects=settings.AUTOMATION_MAX_REDIRECTS, timeout=5.0
                    )
                    if lr.status_code >= 400:
                        broken_links.append({"url": full, "status": lr.status_code})
                except Exception:
                    continue

    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to fetch target URL for SEO audit: {exc}",
        )

    # Keyword extraction from real page body text
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True).lower()
    words = [w for w in re.findall(r"[a-z]{4,}", text) if w not in STOP_WORDS]
    freq = Counter(words).most_common(10)
    keyword_suggestions = [
        {"keyword": word, "occurrences": count, "priority": "high" if idx < 3 else "medium"}
        for idx, (word, count) in enumerate(freq)
    ]

    # Scoring & actionable issues/recommendations
    score = 100
    issues = []
    recommendations = []

    if not title:
        score -= 18
        issues.append({"severity": "high", "code": "missing_title", "message": "Missing <title> tag."})
        recommendations.append({"category": "on_page", "action": "Add a unique 50–60 character <title> tag including your primary keyword."})
    elif title_len < 30 or title_len > 65:
        score -= 8
        issues.append({"severity": "medium", "code": "title_length", "message": f"Title length ({title_len} chars) outside optimal 30–65 range."})
        recommendations.append({"category": "on_page", "action": "Refine title tag to 50–60 characters for optimal search snippet display."})

    if not meta_desc:
        score -= 14
        issues.append({"severity": "high", "code": "missing_meta", "message": "Missing meta description."})
        recommendations.append({"category": "on_page", "action": "Write a compelling 120–160 character meta description with a clear value proposition."})
    elif meta_len < 80 or meta_len > 165:
        score -= 6
        issues.append({"severity": "medium", "code": "meta_length", "message": f"Meta description length ({meta_len} chars) outside optimal 80–165 range."})

    if headings_summary.get("h1", 0) == 0:
        score -= 12
        issues.append({"severity": "high", "code": "missing_h1", "message": "No <h1> heading detected."})
        recommendations.append({"category": "content", "action": "Add a single descriptive <h1> heading summarizing the page topic."})
    elif headings_summary.get("h1", 0) > 1:
        score -= 5
        issues.append({"severity": "low", "code": "multiple_h1", "message": f"Found {headings_summary['h1']} <h1> headings."})

    if images_missing_alt > 0:
        penalty = min(10, images_missing_alt * 2)
        score -= penalty
        issues.append({"severity": "medium", "code": "missing_alt", "message": f"{images_missing_alt} image(s) missing alt text."})
        recommendations.append({"category": "accessibility", "action": "Add descriptive alt attributes to all content images."})

    if not has_robots:
        score -= 8
        issues.append({"severity": "medium", "code": "missing_robots", "message": "robots.txt not found or empty."})
        recommendations.append({"category": "technical", "action": "Publish a valid /robots.txt specifying crawl rules and sitemap location."})

    if not has_sitemap:
        score -= 8
        issues.append({"severity": "medium", "code": "missing_sitemap", "message": "sitemap.xml not found."})
        recommendations.append({"category": "technical", "action": "Generate and submit /sitemap.xml to search consoles."})

    if broken_links:
        score -= min(15, len(broken_links) * 5)
        issues.append({"severity": "high", "code": "broken_links", "message": f"{len(broken_links)} broken link(s) detected in sample."})
        recommendations.append({"category": "links", "action": "Repair or remove broken links to preserve crawl budget and UX."})

    if elapsed_ms > 2000:
        score -= 10
        issues.append({"severity": "medium", "code": "slow_response", "message": f"Slow TTFB/load response ({elapsed_ms:.0f} ms)."})
        recommendations.append({"category": "performance", "action": "Enable caching, compression, and optimize server response time below 800 ms."})

    score = max(0, min(100, score))
    report = SEOReport(
        website_id=website.id,
        audited_url=safe_url,
        overall_score=score,
        title=title or None,
        title_length=title_len,
        meta_description=meta_desc or None,
        meta_description_length=meta_len,
        headings_summary=headings_summary,
        images_missing_alt=images_missing_alt,
        total_links=total_links,
        broken_links=broken_links,
        has_robots_txt=has_robots,
        has_sitemap_xml=has_sitemap,
        response_time_ms=elapsed_ms,
        page_size_kb=size_kb,
        keyword_suggestions=keyword_suggestions,
        issues=issues,
        recommendations=recommendations,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    if score < 70:
        create_notification(
            db,
            user_id=website.owner_id,
            website_id=website.id,
            category="seo_issue",
            severity="warning",
            title=f"SEO score {score}/100 on {website.domain}",
            message=f"SEO audit found {len(issues)} issue(s) requiring attention on {safe_url}.",
        )
    return report
