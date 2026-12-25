"use client";

import React, { useState } from "react";
import Link from "next/link";
import { apiFetch } from "@/lib/api";
import { ErrorBanner } from "@/components/ui";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [token, setToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [step, setStep] = useState<"request" | "reset" | "done">("request");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await apiFetch<{ message: string; dev_reset_token?: string }>(
        "/auth/forgot-password",
        { method: "POST", body: JSON.stringify({ email }) }
      );
      setMessage(res.message);
      if (res.dev_reset_token) setToken(res.dev_reset_token);
      setStep("reset");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const res = await apiFetch<{ message: string }>("/auth/reset-password", {
        method: "POST",
        body: JSON.stringify({ token, new_password: newPassword }),
      });
      setMessage(res.message);
      setStep("done");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-[var(--color-background)]">
      <div className="w-full max-w-md jw-card p-8">
        <h1 className="text-xl font-bold mb-2">Reset Password</h1>
        <p className="text-xs text-[var(--color-foreground-muted)] mb-6">
          Request a secure reset token and choose a new password.
        </p>

        {error && <div className="mb-4"><ErrorBanner message={error} /></div>}
        {message && (
          <div className="mb-4 p-3 rounded-lg bg-blue-50 dark:bg-blue-950 text-xs text-blue-800 dark:text-blue-200 border border-blue-200 dark:border-blue-800">
            {message}
          </div>
        )}

        {step === "request" && (
          <form onSubmit={handleRequest} className="space-y-4">
            <div>
              <label htmlFor="email" className="block text-xs font-medium mb-1">Account email</label>
              <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="jw-input" />
            </div>
            <button type="submit" className="jw-btn-primary w-full py-2.5 text-sm">Send reset token</button>
          </form>
        )}

        {step === "reset" && (
          <form onSubmit={handleReset} className="space-y-4">
            <div>
              <label htmlFor="token" className="block text-xs font-medium mb-1">Reset token</label>
              <input id="token" required value={token} onChange={(e) => setToken(e.target.value)} className="jw-input font-mono text-xs" />
            </div>
            <div>
              <label htmlFor="newPassword" className="block text-xs font-medium mb-1">New password (min 8 chars)</label>
              <input id="newPassword" type="password" required minLength={8} value={newPassword} onChange={(e) => setNewPassword(e.target.value)} className="jw-input" />
            </div>
            <button type="submit" className="jw-btn-primary w-full py-2.5 text-sm">Update password</button>
          </form>
        )}

        <div className="mt-6 text-center text-xs">
          <Link href="/login" className="text-[var(--color-primary)] font-medium hover:underline">
            Back to sign in
          </Link>
        </div>
      </div>
    </div>
  );
}
