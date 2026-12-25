"use client";

import React, { useEffect, useState } from "react";
import { OctagonX, RefreshCw, Radio } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Badge, ErrorBanner, PageHeader, Skeleton, StatCard } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatMs } from "@/lib/utils";

interface MonitoringStatus {
  active_workers: number;
  running_browser_tests: number;
  running_simulations: number;
  recent_errors: number;
  browser_sessions: Array<{
    id: number;
    job_id: number;
    website_id: number;
    status: string;
    engine: string;
    duration_ms: number | null;
    pages_checked: number;
    errors_found: number;
    summary: string;
    created_at: string;
  }>;
  simulations: Array<{
    id: number;
    name: string;
    status: string;
    current_page: string;
    completed_sessions: number;
    virtual_session_count: number;
    total_requests: number;
    failed_requests: number;
    requests_per_second: number;
    avg_response_time_ms: number;
    error_rate_percent: number;
    created_at: string;
  }>;
}

export default function MonitoringPage() {
  const { pushToast } = useToast();
  const [data, setData] = useState<MonitoringStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setError("");
    try {
      const res = await apiFetch<MonitoringStatus>("/monitoring/status");
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load live monitoring.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const timer = setInterval(load, 5000);
    return () => clearInterval(timer);
  }, []);

  const handleCancelAll = async () => {
    try {
      const res = await apiFetch<{ cancelled_tests: number; stopped_simulations: number }>(
        "/monitoring/cancel-all",
        { method: "POST" }
      );
      pushToast(
        `Stopped ${res.cancelled_tests} test(s) and ${res.stopped_simulations} simulation(s).`,
        "info"
      );
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Cancel all failed.", "error");
    }
  };

  return (
    <div>
      <PageHeader
        title="Live Monitoring Command Center"
        description="Auto-refreshing view of active workers, running browser sessions, load-test progress, and errors (5s polling)."
        breadcrumb={[{ label: "Command Center", href: "/dashboard" }, { label: "Live Monitoring" }]}
        actions={
          <>
            <button onClick={load} className="jw-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5">
              <RefreshCw className="w-3.5 h-3.5" /> Refresh
            </button>
            <button
              onClick={handleCancelAll}
              className="px-3 py-2 text-xs font-semibold rounded-lg bg-red-600 text-white hover:bg-red-700 inline-flex items-center gap-1.5"
            >
              <OctagonX className="w-3.5 h-3.5" /> Cancel All Jobs
            </button>
          </>
        }
      />

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading || !data ? (
        <Skeleton className="h-64" />
      ) : (
        <div className="space-y-6">
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Active Workers" value={data.active_workers} icon={<Radio className="w-4 h-4" />} accent="royal" />
            <StatCard label="Running Browser Tests" value={data.running_browser_tests} accent="royal" />
            <StatCard label="Running Simulations" value={data.running_simulations} accent="amber" />
            <StatCard label="Recent Errors" value={data.recent_errors} accent={data.recent_errors > 0 ? "amber" : "success"} />
          </div>

          <div className="jw-card p-5 overflow-x-auto">
            <h2 className="text-sm font-semibold mb-3">Simulation Experiments</h2>
            {data.simulations.length === 0 ? (
              <p className="text-xs text-[var(--color-foreground-muted)] py-4">No simulation experiments yet.</p>
            ) : (
              <table className="w-full text-xs text-left">
                <thead className="border-b border-[var(--color-border)] text-[var(--color-foreground-muted)]">
                  <tr>
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Progress</th>
                    <th className="py-2 pr-4">Current Page</th>
                    <th className="py-2 pr-4">Failed</th>
                    <th className="py-2">RPS / Latency</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {data.simulations.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2.5 pr-4 font-medium">{s.name}</td>
                      <td className="py-2.5 pr-4"><Badge variant={s.status === "completed" ? "success" : s.status === "running" ? "royal" : "neutral"}>{s.status}</Badge></td>
                      <td className="py-2.5 pr-4 tabular-nums">{s.completed_sessions}/{s.virtual_session_count}</td>
                      <td className="py-2.5 pr-4 max-w-[180px] truncate">{s.current_page || "—"}</td>
                      <td className="py-2.5 pr-4 tabular-nums">{s.failed_requests}</td>
                      <td className="py-2.5 tabular-nums">{s.requests_per_second} RPS · {formatMs(s.avg_response_time_ms)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>

          <div className="jw-card p-5 overflow-x-auto">
            <h2 className="text-sm font-semibold mb-3">Recent Browser Test Sessions</h2>
            {data.browser_sessions.length === 0 ? (
              <p className="text-xs text-[var(--color-foreground-muted)] py-4">No browser test sessions yet.</p>
            ) : (
              <table className="w-full text-xs text-left">
                <thead className="border-b border-[var(--color-border)] text-[var(--color-foreground-muted)]">
                  <tr>
                    <th className="py-2 pr-4">Run</th>
                    <th className="py-2 pr-4">Status</th>
                    <th className="py-2 pr-4">Engine</th>
                    <th className="py-2 pr-4">Pages</th>
                    <th className="py-2 pr-4">Errors</th>
                    <th className="py-2 pr-4">Duration</th>
                    <th className="py-2">Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--color-border)]">
                  {data.browser_sessions.map((b) => (
                    <tr key={b.id}>
                      <td className="py-2.5 pr-4 font-mono">#{b.id}</td>
                      <td className="py-2.5 pr-4"><Badge variant={b.status === "passed" ? "success" : b.status === "failed" || b.status === "error" ? "danger" : "neutral"}>{b.status}</Badge></td>
                      <td className="py-2.5 pr-4 text-[var(--color-foreground-muted)]">{b.engine}</td>
                      <td className="py-2.5 pr-4 tabular-nums">{b.pages_checked}</td>
                      <td className="py-2.5 pr-4 tabular-nums">{b.errors_found}</td>
                      <td className="py-2.5 pr-4 tabular-nums">{formatMs(b.duration_ms)}</td>
                      <td className="py-2.5 text-[var(--color-foreground-muted)]">{formatDate(b.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
