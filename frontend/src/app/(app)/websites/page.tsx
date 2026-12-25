"use client";

import React, { useEffect, useState } from "react";
import { Activity, CheckCircle2, Globe, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { VerificationChallenge, Website } from "@/lib/types";
import { Badge, EmptyState, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatMs } from "@/lib/utils";

export default function WebsitesPage() {
  const { pushToast } = useToast();
  const [websites, setWebsites] = useState<Website[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [name, setName] = useState("");
  const [url, setUrl] = useState("");
  const [description, setDescription] = useState("");
  const [authorized, setAuthorized] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [challenge, setChallenge] = useState<VerificationChallenge | null>(null);

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const list = await apiFetch<Website[]>("/websites");
      setWebsites(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load websites.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiFetch<Website>("/websites", {
        method: "POST",
        body: JSON.stringify({ name, url, description, is_authorized_for_testing: authorized }),
      });
      setName("");
      setUrl("");
      setDescription("");
      pushToast("Website added successfully.", "success");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Could not add website.", "error");
    } finally {
      setSubmitting(false);
    }
  };

  const handlePing = async (id: number) => {
    try {
      await apiFetch<Website>(`/websites/${id}/check-status`, { method: "POST" });
      pushToast("Status check completed.", "success");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Status check failed.", "error");
    }
  };

  const handleDelete = async (id: number, domain: string) => {
    try {
      await apiFetch(`/websites/${id}`, { method: "DELETE" });
      pushToast(`Deleted ${domain}.`, "info");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Delete failed.", "error");
    }
  };

  const handleInitVerify = async (id: number) => {
    try {
      const ch = await apiFetch<VerificationChallenge>(`/websites/${id}/verify/init`, {
        method: "POST",
        body: JSON.stringify({ method: "meta_tag" }),
      });
      setChallenge(ch);
      pushToast("Verification challenge generated.", "info");
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Could not start verification.", "error");
    }
  };

  const handleVerifyNow = async (ch: VerificationChallenge) => {
    try {
      const res = await apiFetch<VerificationChallenge>(
        `/websites/${ch.website_id}/verify/${ch.id}/check`,
        { method: "POST" }
      );
      setChallenge(res);
      pushToast(res.verified ? "Ownership verified!" : res.last_error || "Token not found yet.", res.verified ? "success" : "error");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Verification check failed.", "error");
    }
  };

  return (
    <div>
      <PageHeader
        title="Website Management"
        description="Register websites, verify ownership, monitor uptime, and manage testing authorization."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "My Websites" }]}
      />

      <form onSubmit={handleAdd} className="jw-card p-5 mb-6 grid sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
        <div>
          <label className="block text-xs font-medium mb-1">Website name</label>
          <input required value={name} onChange={(e) => setName(e.target.value)} className="jw-input" placeholder="My SaaS App" />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Public URL (https://...)</label>
          <input required value={url} onChange={(e) => setUrl(e.target.value)} className="jw-input" placeholder="https://example.com" />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Notes</label>
          <input value={description} onChange={(e) => setDescription(e.target.value)} className="jw-input" placeholder="Production marketing site" />
        </div>
        <div className="flex flex-col gap-2">
          <label className="flex items-center gap-2 text-xs">
            <input type="checkbox" checked={authorized} onChange={(e) => setAuthorized(e.target.checked)} />
            Authorized for automated testing
          </label>
          <button type="submit" disabled={submitting} className="jw-btn-primary py-2 px-4 text-xs flex items-center justify-center gap-1.5">
            <Plus className="w-3.5 h-3.5" />
            {submitting ? "Adding..." : "Add website"}
          </button>
        </div>
      </form>

      {challenge && (
        <div className="jw-card p-4 mb-6 border-l-4 border-l-blue-700">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="text-xs space-y-1">
              <div className="font-semibold flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-[var(--color-primary)]" />
                Ownership Verification Challenge ({challenge.method})
              </div>
              <p className="font-mono bg-[var(--color-surface-muted)] px-2 py-1 rounded break-all">
                {challenge.instructions}
              </p>
              {challenge.last_error && <p className="text-red-600">{challenge.last_error}</p>}
            </div>
            <div className="flex items-center gap-2 shrink-0">
              {!challenge.verified && (
                <button onClick={() => handleVerifyNow(challenge)} className="jw-btn-primary px-3 py-1.5 text-xs">
                  Verify now
                </button>
              )}
              <button onClick={() => setChallenge(null)} className="px-3 py-1.5 text-xs border border-[var(--color-border-strong)] rounded-lg">
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, i) => <Skeleton key={i} className="h-24" />)}
        </div>
      ) : websites.length === 0 ? (
        <EmptyState
          icon={<Globe className="w-6 h-6" />}
          title="No websites registered yet"
          description="Add a public website above to monitor availability, run SEO audits, and execute authorized browser tests."
        />
      ) : (
        <div className="grid gap-4">
          {websites.map((w) => (
            <div key={w.id} className="jw-card p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div className="space-y-1.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold">{w.name}</h2>
                  <Badge variant={w.status === "online" ? "success" : w.status === "offline" ? "danger" : w.status === "degraded" ? "warning" : "neutral"}>
                    {w.status}
                  </Badge>
                  {w.is_verified && (
                    <Badge variant="royal"><CheckCircle2 className="w-3 h-3" /> Verified</Badge>
                  )}
                  {w.is_authorized_for_testing && (
                    <Badge variant="neutral">Test Authorized</Badge>
                  )}
                </div>
                <div className="text-xs text-[var(--color-foreground-muted)] truncate">{w.url}</div>
                <div className="text-[11px] text-[var(--color-foreground-muted)] flex flex-wrap gap-3">
                  <span>HTTP: {w.last_http_status ?? "—"}</span>
                  <span>Latency: {formatMs(w.last_response_time_ms)}</span>
                  <span>Checked: {formatDate(w.last_checked_at)}</span>
                  <span className="font-mono">Key: {w.tracking_key}</span>
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <button
                  onClick={() => handlePing(w.id)}
                  className="px-3 py-1.5 text-xs font-medium rounded-lg border border-[var(--color-border-strong)] hover:bg-[var(--color-surface-muted)] flex items-center gap-1"
                >
                  <Activity className="w-3.5 h-3.5" /> Check status
                </button>
                {!w.is_verified && (
                  <button
                    onClick={() => handleInitVerify(w.id)}
                    className="px-3 py-1.5 text-xs font-medium rounded-lg border border-blue-200 dark:border-blue-800 text-[var(--color-primary)] hover:bg-blue-50 dark:hover:bg-blue-950"
                  >
                    Verify owner
                  </button>
                )}
                <button
                  aria-label={`Delete ${w.name}`}
                  onClick={() => handleDelete(w.id, w.domain)}
                  className="p-1.5 rounded-lg border border-red-200 dark:border-red-900 text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
