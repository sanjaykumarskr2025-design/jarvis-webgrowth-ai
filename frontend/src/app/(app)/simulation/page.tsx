"use client";

import React, { useEffect, useState } from "react";
import { Gauge, Pause, Play, Plus, Square, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { Website } from "@/lib/types";
import { Badge, EmptyState, ErrorBanner, PageHeader, Skeleton, StatCard } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatMs } from "@/lib/utils";

interface SimulationExp {
  id: number;
  website_id: number;
  name: string;
  status: string;
  traffic_type: string;
  virtual_session_count: number;
  concurrent_browsers: number;
  test_duration_seconds: number;
  request_rate_per_min: number;
  completed_sessions: number;
  total_requests: number;
  failed_requests: number;
  requests_per_second: number;
  avg_response_time_ms: number;
  error_rate_percent: number;
  status_code_distribution: Record<string, number>;
  created_at: string;
}

interface Limits {
  max_sessions: number;
  max_concurrent: number;
  max_rps: number;
}

export default function SimulationPage() {
  const { pushToast } = useToast();
  const [websites, setWebsites] = useState<Website[]>([]);
  const [experiments, setExperiments] = useState<SimulationExp[]>([]);
  const [limits, setLimits] = useState<Limits | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [runningId, setRunningId] = useState<number | null>(null);

  const [websiteId, setWebsiteId] = useState("");
  const [name, setName] = useState("");
  const [sessions, setSessions] = useState(5);
  const [concurrency, setConcurrency] = useState(2);
  const [duration, setDuration] = useState(15);
  const [ratePerMin, setRatePerMin] = useState(30);
  const [pages, setPages] = useState("/");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [ws, exps, lim] = await Promise.all([
        apiFetch<Website[]>("/websites"),
        apiFetch<SimulationExp[]>("/simulations"),
        apiFetch<Limits>("/simulations/limits"),
      ]);
      setWebsites(ws);
      setExperiments(exps);
      setLimits(lim);
      if (!websiteId && ws.length) setWebsiteId(String(ws[0].id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load traffic simulations.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!websiteId) return;
    try {
      await apiFetch("/simulations", {
        method: "POST",
        body: JSON.stringify({
          website_id: Number(websiteId),
          name,
          virtual_session_count: Number(sessions),
          concurrent_browsers: Number(concurrency),
          test_duration_seconds: Number(duration),
          request_rate_per_min: Number(ratePerMin),
          page_sequence: pages.split(",").map((p) => p.trim()).filter(Boolean),
        }),
      });
      setName("");
      pushToast("Controlled load-test experiment created.", "success");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Could not create experiment.", "error");
    }
  };

  const handleRun = async (id: number) => {
    setRunningId(id);
    try {
      const res = await apiFetch<SimulationExp>(`/simulations/${id}/run`, { method: "POST" });
      pushToast(`Simulation ${res.status}: ${res.total_requests} reqs, ${res.error_rate_percent}% errors`, "success");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Simulation failed.", "error");
    } finally {
      setRunningId(null);
    }
  };

  const handleControl = async (id: number, action: "pause" | "run" | "stop") => {
    try {
      await apiFetch(`/simulations/${id}/control?action=${action}`, { method: "POST" });
      pushToast(`Simulation set to ${action}.`, "info");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Control failed.", "error");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await apiFetch(`/simulations/${id}`, { method: "DELETE" });
      pushToast("Experiment deleted.", "info");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Delete failed.", "error");
    }
  };

  return (
    <div>
      <PageHeader
        title="Traffic Simulation (Load Testing)"
        description="Run controlled, rate-limited virtual session experiments strictly against your own authorized websites. Always tagged as load_test traffic."
        breadcrumb={[{ label: "Command Center", href: "/dashboard" }, { label: "Traffic Simulation" }]}
        actions={
          limits && (
            <Badge variant="test">
              Caps: max {limits.max_sessions} sessions · {limits.max_concurrent} concurrent · {limits.max_rps} RPS
            </Badge>
          )
        }
      />

      <form onSubmit={handleCreate} className="jw-card p-5 mb-6 grid sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
        <div>
          <label className="block text-xs font-medium mb-1">Authorized Website</label>
          <select value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} className="jw-input" required>
            <option value="">Select website...</option>
            {websites.map((w) => (
              <option key={w.id} value={w.id}>{w.name} ({w.domain})</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Experiment Name</label>
          <input required value={name} onChange={(e) => setName(e.target.value)} className="jw-input" placeholder="Homepage Load Check" />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Page Sequence (comma-separated)</label>
          <input value={pages} onChange={(e) => setPages(e.target.value)} className="jw-input" placeholder="/, /about" />
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="block text-xs font-medium mb-1">Sessions</label>
            <input type="number" min={1} max={50} value={sessions} onChange={(e) => setSessions(Number(e.target.value))} className="jw-input" />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Concurrent</label>
            <input type="number" min={1} max={5} value={concurrency} onChange={(e) => setConcurrency(Number(e.target.value))} className="jw-input" />
          </div>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Duration Cap (s)</label>
          <input type="number" min={5} max={120} value={duration} onChange={(e) => setDuration(Number(e.target.value))} className="jw-input" />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Request Rate / min</label>
          <input type="number" min={1} max={60} value={ratePerMin} onChange={(e) => setRatePerMin(Number(e.target.value))} className="jw-input" />
        </div>
        <div className="sm:col-span-2">
          <button type="submit" disabled={!websiteId} className="jw-btn-primary w-full py-2 px-4 text-xs inline-flex items-center justify-center gap-1.5">
            <Plus className="w-3.5 h-3.5" /> Create Simulation Experiment
          </button>
        </div>
      </form>

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading ? (
        <Skeleton className="h-64" />
      ) : experiments.length === 0 ? (
        <EmptyState
          icon={<Gauge className="w-6 h-6" />}
          title="No simulation experiments yet"
          description="Create a bounded load-test experiment above to measure response time, RPS, and error percentage on your authorized sites."
        />
      ) : (
        <div className="space-y-4">
          {experiments.map((exp) => (
            <div key={exp.id} className="jw-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-sm">{exp.name}</span>
                  <Badge variant={exp.status === "completed" ? "success" : exp.status === "running" ? "royal" : exp.status === "failed" || exp.status === "stopped" ? "danger" : "neutral"}>
                    {exp.status}
                  </Badge>
                  <Badge variant="test">load_test</Badge>
                  <span className="text-xs text-[var(--color-foreground-muted)]">
                    {formatDate(exp.created_at)}
                  </span>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    disabled={runningId === exp.id}
                    onClick={() => handleRun(exp.id)}
                    className="jw-btn-primary px-3 py-1.5 text-xs inline-flex items-center gap-1"
                  >
                    <Play className="w-3.5 h-3.5" />
                    {runningId === exp.id ? "Running..." : "Start"}
                  </button>
                  <button onClick={() => handleControl(exp.id, "pause")} className="jw-btn-secondary p-1.5" aria-label="Pause simulation">
                    <Pause className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={() => handleControl(exp.id, "stop")} className="jw-btn-secondary p-1.5" aria-label="Stop simulation">
                    <Square className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={() => handleDelete(exp.id)} className="p-1.5 rounded-lg border border-red-200 dark:border-red-900 text-red-600" aria-label="Delete simulation">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <StatCard label="Sessions" value={`${exp.completed_sessions}/${exp.virtual_session_count}`} accent="royal" />
                <StatCard label="RPS" value={exp.requests_per_second} accent="royal" />
                <StatCard label="Avg Latency" value={formatMs(exp.avg_response_time_ms)} accent="success" />
                <StatCard label="Error Rate" value={`${exp.error_rate_percent}%`} accent={exp.error_rate_percent > 5 ? "amber" : "success"} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
