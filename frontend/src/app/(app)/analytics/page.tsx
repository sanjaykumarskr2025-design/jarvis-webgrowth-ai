"use client";

import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { apiFetch, downloadAnalyticsCsv } from "@/lib/api";
import type { AnalyticsReport, Website } from "@/lib/types";
import { ErrorBanner, PageHeader, Skeleton, StatCard } from "@/components/ui";
import {
  BreakdownPieChart,
  ConversionFunnel,
  ConversionLineChart,
  SimpleBarChart,
  TrafficTrendChart,
} from "@/components/charts/AnalyticsCharts";
import { useToast } from "@/components/ui/toast";

export default function AnalyticsPage() {
  const { pushToast } = useToast();
  const [websites, setWebsites] = useState<Website[]>([]);
  const [websiteId, setWebsiteId] = useState("");
  const [days, setDays] = useState(30);
  const [report, setReport] = useState<AnalyticsReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const qs = new URLSearchParams({ days: String(days), include_test_comparison: "true" });
      if (websiteId) qs.set("website_id", websiteId);
      const [ws, rep] = await Promise.all([
        apiFetch<Website[]>("/websites"),
        apiFetch<AnalyticsReport>(`/analytics/report?${qs.toString()}`),
      ]);
      setWebsites(ws);
      setReport(rep);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [websiteId, days]);

  const handleExport = async () => {
    try {
      await downloadAnalyticsCsv(websiteId ? Number(websiteId) : undefined, days);
      pushToast("Analytics CSV exported.", "success");
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Export failed.", "error");
    }
  };

  const likelyHumanCount =
    report?.classification_breakdown.find((c) => c.label === "likely_human")?.count || 0;

  return (
    <div>
      <PageHeader
        title="Analytics & Funnels"
        description="Channel breakdown, devices, countries (when available), landing pages, and conversions — zero fabricated metrics."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "Analytics" }]}
        actions={
          <>
            <select aria-label="Filter by website" value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} className="jw-input w-auto text-xs">
              <option value="">All websites</option>
              {websites.map((w) => (
                <option key={w.id} value={w.id}>{w.name}</option>
              ))}
            </select>
            <select aria-label="Filter by days" value={days} onChange={(e) => setDays(Number(e.target.value))} className="jw-input w-auto text-xs">
              <option value={7}>Last 7 days</option>
              <option value={30}>Last 30 days</option>
              <option value={90}>Last 90 days</option>
            </select>
            <button onClick={handleExport} className="jw-btn-primary px-3 py-2 text-xs flex items-center gap-1.5">
              <Download className="w-3.5 h-3.5" /> Export CSV
            </button>
          </>
        }
      />

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading || !report ? (
        <Skeleton className="h-96" />
      ) : (
        <div className="space-y-6">
          <div className="grid sm:grid-cols-3 gap-4">
            <StatCard label="Genuine Events" value={report.total_genuine_events} sublabel={`Last ${report.period_days} days`} accent="success" />
            <StatCard label="Conversions" value={report.total_conversions} accent="royal" />
            <StatCard label="Test Events (Separated)" value={report.total_test_events_separated} accent="amber" />
          </div>

          <div className="jw-card p-5">
            <h2 className="text-sm font-semibold mb-1">Daily Trends</h2>
            <p className="text-xs text-[var(--color-foreground-muted)] mb-4">{report.data_integrity_note}</p>
            <TrafficTrendChart data={report.trends} />
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="jw-card p-5">
              <h2 className="text-sm font-semibold mb-3">Conversion Funnel (Genuine)</h2>
              <ConversionFunnel
                genuine={report.total_genuine_events}
                engaged={likelyHumanCount}
                conversions={report.total_conversions}
              />
            </div>
            <div className="jw-card p-5">
              <h2 className="text-sm font-semibold mb-3">Conversion Line Trend</h2>
              <ConversionLineChart data={report.trends} />
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="jw-card p-5">
              <h2 className="text-sm font-semibold mb-3">Traffic Sources (Genuine)</h2>
              <BreakdownPieChart data={report.source_breakdown} emptyLabel="No source data yet." />
            </div>
            <div className="jw-card p-5">
              <h2 className="text-sm font-semibold mb-3">Device Categories</h2>
              <BreakdownPieChart data={report.device_breakdown} emptyLabel="No device data yet." />
            </div>
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="jw-card p-5">
              <h2 className="text-sm font-semibold mb-3">Top Landing Pages</h2>
              <SimpleBarChart data={report.top_landing_pages} dataKey="visits" nameKey="page" />
            </div>
            <div className="jw-card p-5">
              <h2 className="text-sm font-semibold mb-3">Country Distribution</h2>
              <SimpleBarChart data={report.country_breakdown} dataKey="value" nameKey="name" />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
