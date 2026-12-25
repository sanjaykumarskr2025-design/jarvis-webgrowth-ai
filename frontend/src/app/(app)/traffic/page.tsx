"use client";

import React, { useEffect, useState } from "react";
import { Activity, AlertTriangle, ShieldCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { TrafficEvent, TrafficSummary } from "@/lib/types";
import { Badge, ErrorBanner, PageHeader, Skeleton, StatCard } from "@/components/ui";
import { formatDate, formatLabel } from "@/lib/utils";

export default function TrafficPage() {
  const [summary, setSummary] = useState<TrafficSummary | null>(null);
  const [events, setEvents] = useState<TrafficEvent[]>([]);
  const [filter, setFilter] = useState<"all" | "genuine" | "test">("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const qs =
        filter === "genuine"
          ? "?is_test_traffic=false&limit=100"
          : filter === "test"
          ? "?is_test_traffic=true&limit=100"
          : "?limit=100";
      const [sum, evs] = await Promise.all([
        apiFetch<TrafficSummary>("/traffic/summary"),
        apiFetch<TrafficEvent[]>(`/traffic/events${qs}`),
      ]);
      setSummary(sum);
      setEvents(evs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load traffic intelligence.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filter]);

  return (
    <div>
      <PageHeader
        title="Traffic Intelligence & Authenticity"
        description="Explainable bot/anomaly detection powered by IsolationForest + heuristic signals. Classifications are probabilistic indicators."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "Traffic Intelligence" }]}
      />

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading || !summary ? (
        <Skeleton className="h-64" />
      ) : (
        <>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            <StatCard label="Genuine Events" value={summary.genuine_events_analyzed} icon={<ShieldCheck className="w-4 h-4" />} />
            <StatCard
              label="Likely Human"
              value={summary.classification_counts.likely_human || 0}
              badge={<Badge variant="success">Probabilistic</Badge>}
            />
            <StatCard
              label="Anomalies Flagged"
              value={summary.anomalies_detected}
              icon={<AlertTriangle className="w-4 h-4 text-amber-600" />}
            />
            <StatCard
              label="Test Traffic Isolated"
              value={summary.automated_test_events_separated}
              badge={<Badge variant="test">Excluded</Badge>}
              icon={<Activity className="w-4 h-4" />}
            />
          </div>

          <div className="jw-card p-4 mb-4 flex flex-wrap items-center justify-between gap-3">
            <p className="text-xs text-[var(--color-foreground-muted)]">{summary.disclaimer}</p>
            <div className="flex gap-1.5">
              {(["all", "genuine", "test"] as const).map((tab) => (
                <button
                  key={tab}
                  onClick={() => setFilter(tab)}
                  className={
                    filter === tab
                      ? "jw-btn-primary px-3 py-1.5 text-xs"
                      : "px-3 py-1.5 text-xs rounded-lg border border-[var(--color-border-strong)]"
                  }
                >
                  {tab === "all" ? "All" : tab === "genuine" ? "Genuine Only" : "Test Bot Only"}
                </button>
              ))}
            </div>
          </div>

          <div className="jw-card overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-[var(--color-border)] bg-[var(--color-surface-muted)] text-[var(--color-foreground-muted)]">
                <tr>
                  <th className="py-3 px-4">Type</th>
                  <th className="py-3 px-4">Channel / Page</th>
                  <th className="py-3 px-4">Classification</th>
                  <th className="py-3 px-4">Confidence</th>
                  <th className="py-3 px-4">Quality</th>
                  <th className="py-3 px-4">Reasons</th>
                  <th className="py-3 px-4">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {events.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-[var(--color-foreground-muted)]">
                      No traffic events recorded for this filter yet.
                    </td>
                  </tr>
                ) : (
                  events.map((ev) => (
                    <tr key={ev.id}>
                      <td className="py-3 px-4">
                        {ev.is_test_traffic ? (
                          <Badge variant="test">Test Traffic</Badge>
                        ) : (
                          <Badge variant="royal">Tracked</Badge>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-medium">{formatLabel(ev.source_channel)}</div>
                        <div className="text-[11px] text-[var(--color-foreground-muted)]">{ev.landing_page}</div>
                      </td>
                      <td className="py-3 px-4">
                        <Badge
                          variant={
                            ev.classification?.label === "likely_human"
                              ? "success"
                              : ev.classification?.label === "known_test_bot"
                              ? "test"
                              : "warning"
                          }
                        >
                          {formatLabel(ev.classification?.label || "unclassified")}
                        </Badge>
                      </td>
                      <td className="py-3 px-4 tabular-nums">
                        {ev.classification ? `${Math.round(ev.classification.confidence_score * 100)}%` : "—"}
                      </td>
                      <td className="py-3 px-4 tabular-nums">
                        {ev.classification ? `${ev.classification.quality_score}/100` : "—"}
                      </td>
                      <td className="py-3 px-4 max-w-xs text-[11px] text-[var(--color-foreground-muted)]">
                        {ev.classification?.reasons?.join(" ") || "—"}
                      </td>
                      <td className="py-3 px-4 whitespace-nowrap text-[var(--color-foreground-muted)]">
                        {formatDate(ev.created_at)}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
