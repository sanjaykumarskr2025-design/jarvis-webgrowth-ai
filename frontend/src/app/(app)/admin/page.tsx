"use client";

import React, { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { AuditLogItem, User } from "@/lib/types";
import { Badge, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { useToast } from "@/components/ui/toast";
import { formatDate } from "@/lib/utils";

export default function AdminPage() {
  const { user } = useAuth();
  const { pushToast } = useToast();
  const [users, setUsers] = useState<User[]>([]);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [u, l] = await Promise.all([
        apiFetch<User[]>("/admin/users"),
        apiFetch<AuditLogItem[]>("/admin/audit-logs?limit=50"),
      ]);
      setUsers(u);
      setLogs(l);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load admin console.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user?.role === "admin") load();
    else setLoading(false);
  }, [user]);

  const handleRoleChange = async (userId: number, roleName: string) => {
    try {
      await apiFetch(`/admin/users/${userId}/role`, {
        method: "PATCH",
        body: JSON.stringify({ role_name: roleName }),
      });
      pushToast("User role updated.", "success");
      await load();
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Role update failed.", "error");
    }
  };

  if (user?.role !== "admin") {
    return <ErrorBanner message="Administrator access is required to view this page." />;
  }

  return (
    <div>
      <PageHeader
        title="Administration & Audit Logs"
        description="Manage workspace user roles, access status, and review security audit events."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "Admin" }]}
      />

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={load} /></div>}

      {loading ? (
        <Skeleton className="h-64" />
      ) : (
        <div className="space-y-6">
          <div className="jw-card overflow-x-auto">
            <div className="px-5 py-3 border-b border-[var(--color-border)] text-sm font-semibold">
              Users ({users.length})
            </div>
            <table className="w-full text-xs text-left">
              <thead className="border-b border-[var(--color-border)] text-[var(--color-foreground-muted)]">
                <tr>
                  <th className="py-2.5 px-4">Name</th>
                  <th className="py-2.5 px-4">Email</th>
                  <th className="py-2.5 px-4">Role</th>
                  <th className="py-2.5 px-4">Status</th>
                  <th className="py-2.5 px-4">Joined</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="py-2.5 px-4 font-medium">{u.full_name}</td>
                    <td className="py-2.5 px-4">{u.email}</td>
                    <td className="py-2.5 px-4">
                      <select
                        value={u.role}
                        onChange={(e) => handleRoleChange(u.id, e.target.value)}
                        className="jw-input w-28 py-1 text-xs"
                      >
                        <option value="admin">admin</option>
                        <option value="user">user</option>
                        <option value="analyst">analyst</option>
                      </select>
                    </td>
                    <td className="py-2.5 px-4">
                      <Badge variant={u.is_active ? "success" : "danger"}>
                        {u.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </td>
                    <td className="py-2.5 px-4 text-[var(--color-foreground-muted)]">{formatDate(u.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="jw-card overflow-x-auto">
            <div className="px-5 py-3 border-b border-[var(--color-border)] text-sm font-semibold">
              Recent Security Audit Logs
            </div>
            <table className="w-full text-xs text-left">
              <thead className="border-b border-[var(--color-border)] text-[var(--color-foreground-muted)]">
                <tr>
                  <th className="py-2.5 px-4">Action</th>
                  <th className="py-2.5 px-4">Resource</th>
                  <th className="py-2.5 px-4">User ID</th>
                  <th className="py-2.5 px-4">IP</th>
                  <th className="py-2.5 px-4">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--color-border)]">
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="py-2.5 px-4 font-mono">{l.action}</td>
                    <td className="py-2.5 px-4">{l.resource_type} {l.resource_id ? `#${l.resource_id}` : ""}</td>
                    <td className="py-2.5 px-4">{l.user_id ?? "—"}</td>
                    <td className="py-2.5 px-4 font-mono">{l.ip_address ?? "—"}</td>
                    <td className="py-2.5 px-4 text-[var(--color-foreground-muted)]">{formatDate(l.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
