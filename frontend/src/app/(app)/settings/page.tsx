"use client";

import React, { useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { PageHeader } from "@/components/ui";
import { useToast } from "@/components/ui/toast";

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const { pushToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [prefs, setPrefs] = useState<Record<string, boolean>>({
    downtime_alerts: true,
    failed_test_alerts: true,
    seo_alerts: true,
    traffic_spike_alerts: true,
    job_completion_alerts: true,
    ...(user?.notification_preferences || {}),
  });

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/settings/profile", {
        method: "PATCH",
        body: JSON.stringify({ full_name: fullName, notification_preferences: prefs }),
      });
      await refreshUser();
      pushToast("Profile & notification preferences saved.", "success");
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Save failed.", "error");
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/settings/change-password", {
        method: "POST",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      setCurrentPassword("");
      setNewPassword("");
      pushToast("Password updated.", "success");
    } catch (err) {
      pushToast(err instanceof Error ? err.message : "Password change failed.", "error");
    }
  };

  const prefLabels: Array<[string, string]> = [
    ["downtime_alerts", "Website downtime alerts"],
    ["failed_test_alerts", "Failed automated test alerts"],
    ["seo_alerts", "SEO issue alerts (score < 70)"],
    ["traffic_spike_alerts", "Unusual traffic anomaly alerts"],
    ["job_completion_alerts", "Test job completion notifications"],
  ];

  return (
    <div className="max-w-3xl">
      <PageHeader
        title="Settings"
        description="Manage your profile, notification preferences, and account security."
        breadcrumb={[{ label: "Overview", href: "/dashboard" }, { label: "Settings" }]}
      />

      <form onSubmit={handleSaveProfile} className="jw-card p-6 mb-6 space-y-5">
        <h2 className="text-sm font-semibold">Profile &amp; Preferences</h2>
        <div>
          <label className="block text-xs font-medium mb-1">Full name</label>
          <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="jw-input" required />
        </div>
        <div>
          <label className="block text-xs font-medium mb-2">Email</label>
          <div className="text-sm text-[var(--color-foreground-muted)]">{user?.email}</div>
        </div>
        <div className="space-y-2">
          <div className="text-xs font-medium">Notification preferences</div>
          {prefLabels.map(([key, label]) => (
            <label key={key} className="flex items-center gap-2 text-xs cursor-pointer">
              <input
                type="checkbox"
                checked={Boolean(prefs[key])}
                onChange={(e) => setPrefs((p) => ({ ...p, [key]: e.target.checked }))}
              />
              {label}
            </label>
          ))}
        </div>
        <button type="submit" className="jw-btn-primary px-5 py-2 text-xs">Save changes</button>
      </form>

      <form onSubmit={handleChangePassword} className="jw-card p-6 space-y-4">
        <h2 className="text-sm font-semibold">Change Password</h2>
        <div>
          <label className="block text-xs font-medium mb-1">Current password</label>
          <input type="password" required value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} className="jw-input" />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">New password (min 8 chars)</label>
          <input type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="jw-input" />
        </div>
        <button type="submit" className="jw-btn-primary px-5 py-2 text-xs">Update password</button>
      </form>
    </div>
  );
}
