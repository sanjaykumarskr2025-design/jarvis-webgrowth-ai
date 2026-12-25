"use client";

import React, { useEffect, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { apiFetch } from "@/lib/api";
import type { NotificationItem } from "@/lib/types";
import { Badge, EmptyState, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate, formatLabel } from "@/lib/utils";

export default function NotificationsPage() {
  const { pushToast } = useToast();
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setItems(await apiFetch<NotificationItem[]>("/notifications?limit=100"));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load notifications.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: number) => {
    await apiFetch(`/notifications/${id}/read`, { method: "POST" });
    await load();
  };

  const markAllRead = async () => {
    await apiFetch("/notifications/read-all", { method: "POST" });
    pushToast("All notifications marked as read.", "success");
    await load();
  };

  return (
    <div>
      <PageHeader
        title="Notifications & Alerts"
        description="Downtime warnings, failed automated tests, SEO issues, and unusual traffic alerts."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "Notifications" }]}
        actions={
          items.some((i) => !i.is_read) && (
            <button onClick={markAllRead} className="jw-btn-primary px-3 py-2 text-xs flex items-center gap-1.5">
              <CheckCheck className="w-3.5 h-3.5" /> Mark all read
            </button>
          )
        }
      />

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading ? (
        <Skeleton className="h-48" />
      ) : items.length === 0 ? (
        <EmptyState
          icon={<Bell className="w-6 h-6" />}
          title="All caught up"
          description="No downtime, SEO, test failure, or traffic anomaly alerts have been triggered."
        />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <div
              key={n.id}
              className={`jw-card p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${
                n.is_read ? "opacity-75" : "border-l-4 border-l-[#1E40AF]"
              }`}
            >
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={n.severity === "critical" ? "danger" : n.severity === "warning" ? "warning" : "royal"}>
                    {formatLabel(n.category)}
                  </Badge>
                  <span className="text-sm font-semibold">{n.title}</span>
                </div>
                <p className="text-xs text-[var(--color-foreground-muted)]">{n.message}</p>
                <div className="text-[11px] text-[var(--color-foreground-muted)]">{formatDate(n.created_at)}</div>
              </div>
              {!n.is_read && (
                <button onClick={() => markRead(n.id)} className="px-3 py-1.5 text-xs rounded-lg border border-[var(--color-border-strong)] shrink-0">
                  Mark read
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
