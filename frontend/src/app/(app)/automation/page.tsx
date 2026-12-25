"use client";

import React, { useEffect, useState } from "react";
import { Bot, Play, Plus, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { BrowserTestExecution, BrowserTestJob, Website } from "@/lib/types";
import { Badge, EmptyState, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatLabel, formatMs } from "@/lib/utils";

export default function AutomationPage() {
  const { pushToast } = useToast();
  const [websites, setWebsites] = useState<Website[]>([]);
  const [jobs, setJobs] = useState<BrowserTestJob[]>([]);
  const [executions, setExecutions] = useState<BrowserTestExecution[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [runningJobId, setRunningJobId] = useState<number | null>(null);

  const [websiteId, setWebsiteId] = useState<string>("");
  const [name, setName] = useState("");
  const [targetPath, setTargetPath] = useState("/");
  const [scenario, setScenario] = useState("navigation_check");
  const [deviceProfile, setDeviceProfile] = useState("desktop");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [ws, js, exs] = await Promise.all([
        apiFetch<Website[]>("/websites"),
        apiFetch<BrowserTestJob[]>("/automation/jobs"),
        apiFetch<BrowserTestExecution[]>("/automation/executions?limit=20"),
      ]);
      setWebsites(ws);
      setJobs(js);
      setExecutions(exs);
      if (!websiteId && ws.length) setWebsiteId(String(ws[0].id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load automation data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreateJob = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!websiteId) return;
    const viewport =
      deviceProfile === "mobile"
        ? { width: 390, height: 844 }
        : deviceProfile === "tablet"
        ? { width: 768, height: 1024 }
        : { width: 1280, height: 720 };
    try {
      await apiFetch("/automation/jobs", {
        method: "POST",
        body: JSON.stringify({
          website_id: Number(websiteId),
          name,
          target_path: targetPath || "/",
          scenario,
          device_profile: deviceProfile,
          viewport_width: viewport.width,
          viewport_height: viewport.height,
        }),
      });
      setName("");
      pushToast("Automation test job created.", "success");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Could not create job.", "error");
    }
  };

  const handleRun = async (jobId: number) => {
    setRunningJobId(jobId);
    try {
      const ex = await apiFetch<BrowserTestExecution>(`/automation/jobs/${jobId}/run`, { method: "POST" });
      pushToast(`Test finished: ${ex.status.toUpperCase()}`, ex.status === "passed" ? "success" : "info");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Execution failed.", "error");
    } finally {
      setRunningJobId(null);
    }
  };

  const handleDelete = async (jobId: number) => {
    try {
      await apiFetch(`/automation/jobs/${jobId}`, { method: "DELETE" });
      pushToast("Test job removed.", "info");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Delete failed.", "error");
    }
  };

  return (
    <div>
      <PageHeader
        title="Browser Automation & Testing"
        description="Run isolated test sessions strictly against verified or authorized websites. All traffic is flagged as automated test traffic."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "Browser Automation" }]}
      />

      <form onSubmit={handleCreateJob} className="jw-card p-5 mb-6 grid sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
        <div>
          <label className="block text-xs font-medium mb-1">Authorized website</label>
          <select value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} className="jw-input" required>
            <option value="">Select website...</option>
            {websites.map((w) => (
              <option key={w.id} value={w.id}>{w.name} ({w.domain})</option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Job name</label>
          <input required value={name} onChange={(e) => setName(e.target.value)} className="jw-input" placeholder="Homepage Nav Check" />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Scenario</label>
          <select value={scenario} onChange={(e) => setScenario(e.target.value)} className="jw-input">
            <option value="navigation_check">Navigation check</option>
            <option value="link_audit">Broken link audit</option>
            <option value="form_validation">Form inspection</option>
            <option value="performance_load">Performance load</option>
            <option value="responsive_viewport">Responsive viewport</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Device &amp; Path</label>
          <div className="flex gap-1.5">
            <select value={deviceProfile} onChange={(e) => setDeviceProfile(e.target.value)} className="jw-input w-28">
              <option value="desktop">Desktop</option>
              <option value="tablet">Tablet</option>
              <option value="mobile">Mobile</option>
            </select>
            <input value={targetPath} onChange={(e) => setTargetPath(e.target.value)} className="jw-input" placeholder="/" />
          </div>
        </div>
        <button type="submit" disabled={!websiteId} className="jw-btn-primary py-2 px-4 text-xs flex items-center justify-center gap-1.5">
          <Plus className="w-3.5 h-3.5" /> Create job
        </button>
      </form>

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading ? (
        <Skeleton className="h-64" />
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={<Bot className="w-6 h-6" />}
          title="No browser test jobs configured"
          description="Create your first test job for an authorized website to check availability, links, headers, and load latency."
        />
      ) : (
        <div className="grid gap-4 mb-8">
          {jobs.map((job) => (
            <div key={job.id} className="jw-card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold text-sm">{job.name}</span>
                  <Badge variant="royal">{formatLabel(job.scenario)}</Badge>
                  <Badge variant="neutral">{job.device_profile} · {job.viewport_width}x{job.viewport_height}</Badge>
                </div>
                <div className="text-xs text-[var(--color-foreground-muted)] mt-1">
                  {job.website_domain}{job.target_path} · Last run: {formatDate(job.last_run_at)}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  disabled={runningJobId === job.id}
                  onClick={() => handleRun(job.id)}
                  className="jw-btn-primary px-3 py-1.5 text-xs flex items-center gap-1.5"
                >
                  <Play className="w-3.5 h-3.5" />
                  {runningJobId === job.id ? "Running..." : "Run now"}
                </button>
                <button
                  aria-label={`Delete ${job.name}`}
                  onClick={() => handleDelete(job.id)}
                  className="p-1.5 rounded-lg border border-red-200 dark:border-red-900 text-red-600"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {executions.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-base font-semibold">Execution History &amp; Reports</h2>
          {executions.map((ex) => (
            <div key={ex.id} className="jw-card p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-semibold">Execution #{ex.id}</span>
                  <Badge variant={ex.status === "passed" ? "success" : ex.status === "failed" || ex.status === "error" ? "danger" : "neutral"}>
                    {ex.status}
                  </Badge>
                  <Badge variant="test">Automated Test Traffic</Badge>
                  <span className="text-xs text-[var(--color-foreground-muted)]">{ex.engine}</span>
                </div>
                <span className="text-xs text-[var(--color-foreground-muted)] tabular-nums">
                  {formatMs(ex.duration_ms)} · {formatDate(ex.created_at)}
                </span>
              </div>
              <p className="text-xs">{ex.summary}</p>
              {ex.results?.length > 0 && (
                <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
                  {ex.results.map((r) => (
                    <div key={r.id} className="p-2.5 rounded-lg bg-[var(--color-surface-muted)] text-xs">
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="font-semibold">{r.check_name}</span>
                        <Badge variant={r.status === "pass" ? "success" : r.status === "fail" ? "danger" : "warning"}>
                          {r.status}
                        </Badge>
                      </div>
                      <p className="text-[11px] text-[var(--color-foreground-muted)]">{r.message}</p>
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
