"use client";

import React, { useEffect, useState } from "react";
import { Download, FileText, SearchCheck, Bot } from "lucide-react";
import { apiFetch, downloadAnalyticsCsv } from "@/lib/api";
import type { BrowserTestExecution, SEOReport } from "@/lib/types";
import { Badge, EmptyState, ErrorBanner, PageHeader, Skeleton, Tabs } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatMs } from "@/lib/utils";

export default function ReportsPage() {
  const { pushToast } = useToast();
  const [tab, setTab] = useState<"seo" | "automation">("seo");
  const [seoReports, setSeoReports] = useState<SEOReport[]>([]);
  const [executions, setExecutions] = useState<BrowserTestExecution[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [s, e] = await Promise.all([
        apiFetch<SEOReport[]>("/seo/reports?limit=50"),
        apiFetch<BrowserTestExecution[]>("/automation/executions?limit=50"),
      ]);
      setSeoReports(s);
      setExecutions(e);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load reports.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleExport = async () => {
    try {
      await downloadAnalyticsCsv(undefined, 30);
      pushToast("Analytics CSV report downloaded.", "success");
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Export failed.", "error");
    }
  };

  return (
    <div>
      <PageHeader
        title="Reports Center"
        description="Review SEO audit snapshots, automated test execution reports, and export raw analytics data."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "Reports" }]}
        actions={
          <button onClick={handleExport} className="jw-btn-primary px-4 py-2 text-xs inline-flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Export Analytics CSV
          </button>
        }
      />

      <div className="mb-5">
        <Tabs
          value={tab}
          onChange={setTab}
          items={[
            { value: "seo", label: `SEO Reports (${seoReports.length})` },
            { value: "automation", label: `Test Reports (${executions.length})` },
          ]}
        />
      </div>

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading ? (
        <Skeleton className="h-64" />
      ) : tab === "seo" ? (
        seoReports.length === 0 ? (
          <EmptyState
            icon={<SearchCheck className="w-6 h-6" />}
            title="No SEO reports generated yet"
            description="Run an SEO audit from SEO Intelligence to archive snapshots here."
          />
        ) : (
          <div className="jw-card overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-[var(--color-border)] bg-[var(--color-surface-muted)] text-[var(--color-foreground-muted)]">
                <tr>
                  <th className="py-3 px-4">Audited URL</th>
                  <th className="py-3 px-4">Score</th>
                  <th className="py-3 px-4">Issues</th>
                  <th className="py-3 px-4">Broken Links</th>
                  <th className="py-3 px-4">Response</th>
                  <th className="py-3 px-4">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {seoReports.map((r) => (
                  <tr key={r.id} className="hover:bg-[var(--color-surface-muted)]/40">
                    <td className="py-3 px-4 font-medium max-w-xs truncate">{r.audited_url}</td>
                    <td className="py-3 px-4">
                      <Badge variant={r.overall_score >= 80 ? "success" : r.overall_score >= 60 ? "warning" : "danger"}>
                        {r.overall_score}/100
                      </Badge>
                    </td>
                    <td className="py-3 px-4 tabular-nums">{r.issues.length}</td>
                    <td className="py-3 px-4 tabular-nums">{r.broken_links.length}</td>
                    <td className="py-3 px-4 tabular-nums">{formatMs(r.response_time_ms)}</td>
                    <td className="py-3 px-4 whitespace-nowrap text-[var(--color-foreground-muted)]">{formatDate(r.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : executions.length === 0 ? (
        <EmptyState
          icon={<Bot className="w-6 h-6" />}
          title="No automated test reports yet"
          description="Execute a browser automation job to see archived test reports here."
        />
      ) : (
        <div className="jw-card overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="border-b border-[var(--color-border)] bg-[var(--color-surface-muted)] text-[var(--color-foreground-muted)]">
              <tr>
                <th className="py-3 px-4">Run</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Engine</th>
                <th className="py-3 px-4">Pages</th>
                <th className="py-3 px-4">Errors</th>
                <th className="py-3 px-4">Duration</th>
                <th className="py-3 px-4">Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--color-border)]">
              {executions.map((ex) => (
                <tr key={ex.id} className="hover:bg-[var(--color-surface-muted)]/40">
                  <td className="py-3 px-4 font-mono font-semibold">#{ex.id}</td>
                  <td className="py-3 px-4">
                    <Badge variant={ex.status === "passed" ? "success" : ex.status === "failed" || ex.status === "error" ? "danger" : "neutral"}>
                      {ex.status}
                    </Badge>
                  </td>
                  <td className="py-3 px-4 text-[var(--color-foreground-muted)]">{ex.engine}</td>
                  <td className="py-3 px-4 tabular-nums">{ex.pages_checked}</td>
                  <td className="py-3 px-4 tabular-nums">{ex.errors_found}</td>
                  <td className="py-3 px-4 tabular-nums">{formatMs(ex.duration_ms)}</td>
                  <td className="py-3 px-4 whitespace-nowrap text-[var(--color-foreground-muted)]">{formatDate(ex.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="mt-6 jw-card p-4 flex items-center gap-3 text-xs text-[var(--color-foreground-muted)]">
        <FileText className="w-4 h-4 text-[#2563EB] shrink-0" />
        <span>All exported CSV rows preserve the <code className="font-mono">is_test_traffic</code> flag so automated tests remain clearly separated from genuine visitors.</span>
      </div>
    </div>
  );
}
