"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowUpRight,
  Bot,
  Calendar,
  CheckCircle2,
  Globe,
  Link2,
  SearchCheck,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { AnalyticsReport, BrowserTestExecution, BrowserTestJob, DashboardSummary } from "@/lib/types";
import { Badge, Breadcrumbs, ErrorBanner, Skeleton, StatCard } from "@/components/ui";
import {
  BreakdownPieChart,
  ConversionLineChart,
  TrafficTrendChart,
} from "@/components/charts/AnalyticsCharts";
import { formatDate, formatMs } from "@/lib/utils";

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsReport | null>(null);
  const [jobs, setJobs] = useState<BrowserTestJob[]>([]);
  const [executions, setExecutions] = useState<BrowserTestExecution[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [sum, rep, js, exs] = await Promise.all([
        apiFetch<DashboardSummary>("/dashboard/summary"),
        apiFetch<AnalyticsReport>("/analytics/report?days=30&include_test_comparison=true"),
        apiFetch<BrowserTestJob[]>("/automation/jobs"),
        apiFetch<BrowserTestExecution[]>("/automation/executions?limit=50"),
      ]);
      setSummary(sum);
      setAnalytics(rep);
      setJobs(js);
      setExecutions(exs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-24 w-full" />
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-32" />)}
        </div>
        <Skeleton className="h-80" />
      </div>
    );
  }

  if (error || !summary) {
    return <ErrorBanner message={error || "Dashboard unavailable."} onRetry={load} />;
  }

  const m = summary.metrics;
  const completedCount = executions.filter((e) => e.status === "passed").length;
  const failedCount = executions.filter((e) => e.status === "failed" || e.status === "error").length;
  const scheduledCount = jobs.filter((j) => Boolean(j.schedule_cron)).length;

  return (
    <div className="space-y-6">
      {/* A. Welcome Section */}
      <div>
        <Breadcrumbs items={[{ label: "Home", href: "/dashboard" }, { label: "Overview" }]} />
        <div className="jw-command-banner p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wider text-blue-200 mb-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              {m.online_websites}/{m.total_websites} Websites Online · Test Traffic Isolated
            </div>
            <h1 className="text-2xl font-bold tracking-tight">Welcome to JARVIS WebGrowth AI</h1>
            <p className="text-sm text-blue-100/85 mt-1">
              {summary.data_integrity_note}
            </p>
          </div>
          <div className="flex flex-wrap gap-2 shrink-0">
            <Link
              href="/seo"
              className="px-3.5 py-2 text-xs font-semibold rounded-lg bg-white/15 border border-white/25 text-white hover:bg-white/25 transition-colors inline-flex items-center gap-1.5"
            >
              <SearchCheck className="w-3.5 h-3.5" /> Run SEO Audit
            </Link>
            <Link
              href="/automation"
              className="px-3.5 py-2 text-xs font-semibold rounded-lg bg-white text-[#0B1220] hover:bg-blue-50 transition-colors inline-flex items-center gap-1.5"
            >
              <Bot className="w-3.5 h-3.5" /> New Test Job
            </Link>
          </div>
        </div>
      </div>

      {/* B. KPI Cards — 3-Way Separation: Real Visitors vs Automated Test vs Load-Test */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Real Visitor Analytics"
          value={m.total_genuine_visitors}
          sublabel={`Organic: ${m.organic_traffic} · Referral: ${m.referral_traffic}`}
          icon={<Users className="w-4 h-4" />}
          badge={<Badge variant="success">Real Only</Badge>}
          accent="success"
        />
        <StatCard
          label="Automated Test Traffic"
          value={m.automated_test_events}
          sublabel={`${m.total_test_executions} recent browser run(s)`}
          icon={<Bot className="w-4 h-4" />}
          badge={<Badge variant="test">Test Only</Badge>}
          accent="amber"
        />
        <StatCard
          label="Load-Test Traffic"
          value={m.load_test_events ?? 0}
          sublabel="Controlled simulation runs"
          icon={<Activity className="w-4 h-4" />}
          badge={<Badge variant="warning">load_test</Badge>}
          accent="amber"
        />
        <StatCard
          label="Conversion Rate"
          value={`${m.conversion_rate}%`}
          sublabel={`${m.conversions} real conversion(s) · Avg ${formatMs(m.avg_response_time_ms)}`}
          icon={<TrendingUp className="w-4 h-4" />}
          accent="royal"
        />
      </div>

      {/* C. Traffic Analytics Charts */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 jw-card p-5">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div>
              <h2 className="text-sm font-semibold">Daily Visitor Trends vs. Test Traffic</h2>
              <p className="text-xs text-[var(--color-foreground-muted)]">Last 30 days (real backend events)</p>
            </div>
            <Link href="/analytics" className="text-xs font-semibold text-[#2563EB] inline-flex items-center gap-1 hover:underline">
              Analytics <ArrowUpRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <TrafficTrendChart data={analytics?.trends || []} />
        </div>

        <div className="jw-card p-5">
          <h2 className="text-sm font-semibold mb-1">Channel Breakdown</h2>
          <p className="text-xs text-[var(--color-foreground-muted)] mb-3">Organic, referral &amp; other genuine sources</p>
          <BreakdownPieChart data={analytics?.source_breakdown || []} emptyLabel="No genuine traffic sources yet." />
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="jw-card p-5">
          <h2 className="text-sm font-semibold mb-1">Conversion Trend</h2>
          <p className="text-xs text-[var(--color-foreground-muted)] mb-3">Conversions compared against genuine visitor volume</p>
          <ConversionLineChart data={analytics?.trends || []} />
        </div>

        {/* D. Automation Overview */}
        <div className="jw-card p-5 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <Bot className="w-4 h-4 text-[#2563EB]" />
                <h2 className="text-sm font-semibold">Automation Overview</h2>
              </div>
              <Link href="/automation" className="text-xs font-semibold text-[#2563EB] hover:underline">
                Manage
              </Link>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="p-3.5 rounded-lg bg-[var(--color-background)] border border-[var(--color-border)]">
                <div className="text-[11px] text-[var(--color-foreground-muted)] font-medium">Active Test Jobs</div>
                <div className="text-2xl font-bold tabular-nums mt-1">{jobs.filter((j) => j.is_active).length}</div>
              </div>
              <div className="p-3.5 rounded-lg bg-[var(--color-background)] border border-[var(--color-border)]">
                <div className="text-[11px] text-[var(--color-foreground-muted)] font-medium">Completed Tests</div>
                <div className="text-2xl font-bold tabular-nums mt-1 text-emerald-600">{completedCount}</div>
              </div>
              <div className="p-3.5 rounded-lg bg-[var(--color-background)] border border-[var(--color-border)]">
                <div className="text-[11px] text-[var(--color-foreground-muted)] font-medium">Failed Tests</div>
                <div className="text-2xl font-bold tabular-nums mt-1 text-red-600">{failedCount}</div>
              </div>
              <div className="p-3.5 rounded-lg bg-[var(--color-background)] border border-[var(--color-border)]">
                <div className="text-[11px] text-[var(--color-foreground-muted)] font-medium flex items-center gap-1">
                  <Calendar className="w-3 h-3" /> Scheduled Jobs
                </div>
                <div className="text-2xl font-bold tabular-nums mt-1">{scheduledCount}</div>
              </div>
            </div>
          </div>
          <p className="text-[11px] text-[var(--color-foreground-muted)] mt-4">
            Automated test executions are labeled <Badge variant="test">Test Traffic</Badge> and excluded from KPI totals.
          </p>
        </div>
      </div>

      {/* E. AI Recommendations + F. Recent Activity */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="jw-card p-5 flex flex-col">
          <div className="flex items-center gap-2 mb-3">
            <Sparkles className="w-4 h-4 text-[#2563EB]" />
            <h2 className="text-sm font-semibold">AI Recommendations</h2>
          </div>
          <ul className="space-y-2.5 flex-1">
            {summary.recommendations.length ? (
              summary.recommendations.map((rec, i) => (
                <li key={i} className="p-2.5 rounded-lg bg-[var(--color-background)] border border-[var(--color-border)] text-xs flex items-start gap-2 leading-relaxed">
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                  <span>{rec}</span>
                </li>
              ))
            ) : (
              <li className="text-xs text-[var(--color-foreground-muted)]">
                Run an SEO audit or health check to generate recommendations.
              </li>
            )}
          </ul>
          <Link href="/ai-assistant" className="mt-4 jw-btn-primary py-2 text-xs text-center">
            Ask AI Growth Assistant
          </Link>
        </div>

        <div className="lg:col-span-2 jw-card p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-[#2563EB]" />
              <h2 className="text-sm font-semibold">Recent Activity (Automated Test Runs)</h2>
            </div>
            <Link href="/reports" className="text-xs font-semibold text-[#2563EB] hover:underline">
              View Reports
            </Link>
          </div>

          {summary.recent_executions.length === 0 ? (
            <div className="text-xs text-[var(--color-foreground-muted)] py-8 text-center flex flex-col items-center gap-2">
              <Globe className="w-6 h-6 opacity-40" />
              <span>No recent executions yet.</span>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-[var(--color-border)] text-[var(--color-foreground-muted)]">
                  <tr>
                    <th className="py-2 pr-4">Run</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Type</th>
                    <th className="py-2 pr-4">Duration</th>
                    <th className="py-2 pr-4">Summary</th>
                    <th className="py-2">Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {summary.recent_executions.map((ex) => (
                    <tr key={ex.id} className="hover:bg-[var(--color-surface-muted)]/50 transition-colors">
                      <td className="py-2.5 pr-4 font-mono font-semibold">#{ex.id}</td>
                      <td className="py-2.5 pr-4">
                        <Badge variant={ex.status === "passed" ? "success" : ex.status === "failed" || ex.status === "error" ? "danger" : "neutral"}>
                          {ex.status}
                        </Badge>
                      </td>
                      <td className="py-2.5 pr-4"><Badge variant="test">Test Only</Badge></td>
                      <td className="py-2.5 pr-4 tabular-nums">{formatMs(ex.duration_ms)}</td>
                      <td className="py-2.5 pr-4 max-w-xs truncate">{ex.summary}</td>
                      <td className="py-2.5 text-[var(--color-foreground-muted)] whitespace-nowrap">{formatDate(ex.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
