"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, SearchCheck, XCircle } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { SEOReport, Website } from "@/lib/types";
import { Badge, EmptyState, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatMs } from "@/lib/utils";

export default function SEOPage() {
  const { pushToast } = useToast();
  const [websites, setWebsites] = useState<Website[]>([]);
  const [reports, setReports] = useState<SEOReport[]>([]);
  const [websiteId, setWebsiteId] = useState("");
  const [path, setPath] = useState("/");
  const [auditing, setAuditing] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [ws, rs] = await Promise.all([
        apiFetch<Website[]>("/websites"),
        apiFetch<SEOReport[]>("/seo/reports?limit=20"),
      ]);
      setWebsites(ws);
      setReports(rs);
      if (!websiteId && ws.length) setWebsiteId(String(ws[0].id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load SEO reports.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAudit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!websiteId) return;
    setAuditing(true);
    try {
      const rep = await apiFetch<SEOReport>("/seo/audit", {
        method: "POST",
        body: JSON.stringify({ website_id: Number(websiteId), path: path || "/" }),
      });
      pushToast(`SEO audit complete: ${rep.overall_score}/100`, rep.overall_score >= 75 ? "success" : "info");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "SEO audit failed.", "error");
    } finally {
      setAuditing(false);
    }
  };

  return (
    <div>
      <PageHeader
        title="SEO Intelligence"
        description="Live HTML & technical SEO audits covering titles, meta descriptions, headings, broken links, robots.txt, sitemap.xml, and keywords."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "SEO Intelligence" }]}
      />

      <form onSubmit={handleAudit} className="jw-card p-5 mb-6 flex flex-col sm:flex-row gap-3 items-end">
        <div className="flex-1 w-full">
          <label className="block text-xs font-medium mb-1">Website</label>
          <select value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} className="jw-input" required>
            <option value="">Select website...</option>
            {websites.map((w) => (
              <option key={w.id} value={w.id}>{w.name} ({w.domain})</option>
            ))}
          </select>
        </div>
        <div className="w-full sm:w-48">
          <label className="block text-xs font-medium mb-1">Page path</label>
          <input value={path} onChange={(e) => setPath(e.target.value)} className="jw-input" placeholder="/" />
        </div>
        <button type="submit" disabled={auditing || !websiteId} className="jw-btn-primary px-5 py-2 text-xs whitespace-nowrap">
          {auditing ? "Auditing..." : "Run SEO audit"}
        </button>
      </form>

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading ? (
        <Skeleton className="h-64" />
      ) : reports.length === 0 ? (
        <EmptyState
          icon={<SearchCheck className="w-6 h-6" />}
          title="No SEO audits yet"
          description="Select a website and run an audit to analyze real on-page metadata, crawl files, broken links, and keyword density."
        />
      ) : (
        <div className="space-y-4">
          {reports.map((r) => (
            <div key={r.id} className="jw-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="text-sm font-semibold break-all">{r.audited_url}</div>
                  <div className="text-xs text-[var(--color-foreground-muted)]">
                    Audited {formatDate(r.created_at)} · {formatMs(r.response_time_ms)} · {r.page_size_kb} KB
                  </div>
                </div>
                <Badge variant={r.overall_score >= 80 ? "success" : r.overall_score >= 60 ? "warning" : "danger"} className="text-sm px-3 py-1">
                  Score: {r.overall_score}/100
                </Badge>
              </div>

              <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-[var(--color-surface-muted)]">
                  <div className="font-semibold mb-1">Title ({r.title_length} chars)</div>
                  <div className="text-[var(--color-foreground-muted)] truncate">{r.title || "Missing"}</div>
                </div>
                <div className="p-3 rounded-lg bg-[var(--color-surface-muted)]">
                  <div className="font-semibold mb-1">Meta Desc ({r.meta_description_length} chars)</div>
                  <div className="text-[var(--color-foreground-muted)] truncate">{r.meta_description || "Missing"}</div>
                </div>
                <div className="p-3 rounded-lg bg-[var(--color-surface-muted)] flex flex-col gap-1">
                  <div className="flex items-center gap-1.5">
                    {r.has_robots_txt ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" /> : <XCircle className="w-3.5 h-3.5 text-red-600" />}
                    robots.txt
                  </div>
                  <div className="flex items-center gap-1.5">
                    {r.has_sitemap_xml ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" /> : <XCircle className="w-3.5 h-3.5 text-red-600" />}
                    sitemap.xml
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-[var(--color-surface-muted)]">
                  <div className="font-semibold mb-1">Links &amp; Images</div>
                  <div className="text-[var(--color-foreground-muted)]">
                    {r.total_links} links ({r.broken_links.length} broken) · {r.images_missing_alt} missing alt
                  </div>
                </div>
              </div>

              {r.keyword_suggestions?.length > 0 && (
                <div>
                  <div className="text-xs font-semibold mb-2">Extracted Top Keywords</div>
                  <div className="flex flex-wrap gap-1.5">
                    {r.keyword_suggestions.map((k) => (
                      <Badge key={k.keyword} variant="royal">{k.keyword} ({k.occurrences})</Badge>
                    ))}
                  </div>
                </div>
              )}

              {r.issues?.length > 0 && (
                <div className="space-y-1.5">
                  <div className="text-xs font-semibold">Detected Issues</div>
                  {r.issues.map((issue, i) => (
                    <div key={i} className="text-xs flex items-center gap-2">
                      <Badge variant={issue.severity === "high" ? "danger" : issue.severity === "medium" ? "warning" : "neutral"}>
                        {issue.severity}
                      </Badge>
                      <span>{issue.message}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
