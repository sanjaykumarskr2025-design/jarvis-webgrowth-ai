"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { ErrorBanner } from "@/components/ui";

export default function RegisterPage() {
  const { register } = useAuth();
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    setSubmitting(true);
    try {
      await register(fullName, email, password);
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-[var(--color-background)]">
      <div className="hidden lg:flex jw-auth-panel text-white p-12 flex-col justify-between">
        <Link href="/" className="flex items-center gap-3 w-fit">
          <div className="w-10 h-10 rounded-xl bg-white/15 border border-white/25 backdrop-blur-sm flex items-center justify-center font-bold text-lg">
            J
          </div>
          <div>
            <div className="font-bold text-base tracking-tight">JARVIS WebGrowth AI</div>
            <div className="text-xs text-blue-200/85">Authorized Testing &amp; Growth Platform</div>
          </div>
        </Link>

        <div className="max-w-md space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium bg-white/10 border border-white/20 text-blue-100">
            <ShieldCheck className="w-3.5 h-3.5" /> First User Receives Admin Role
          </div>
          <h1 className="text-3xl font-bold tracking-tight leading-tight">
            Launch your ethical testing &amp; organic growth workspace in seconds.
          </h1>
          <ul className="space-y-3 text-sm text-blue-100/90">
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
              bcrypt password hashing + rotating refresh tokens
            </li>
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
              Playwright &amp; async HTTP isolated automation ready
            </li>
            <li className="flex items-center gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
              CSV exports with zero fabricated visitor metrics
            </li>
          </ul>
        </div>

        <div className="text-xs text-blue-200/70">
          Built with FastAPI · PostgreSQL · Next.js 15 · Scikit-learn
        </div>
      </div>

      <div className="flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md jw-card p-8 jw-reveal">
          <div className="flex items-center gap-2.5 mb-6 lg:hidden">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#1E40AF] to-[#2563EB] text-white flex items-center justify-center font-bold">
              J
            </div>
            <div className="font-bold text-base">JARVIS WebGrowth AI</div>
          </div>

          <h2 className="text-2xl font-bold tracking-tight">Create your account</h2>
          <p className="text-sm text-[var(--color-foreground-muted)] mt-1 mb-6">
            Get started with authorized website monitoring &amp; real growth analytics.
          </p>

          {error && <div className="mb-4"><ErrorBanner message={error} /></div>}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="fullName" className="block text-xs font-semibold mb-1.5">Full name</label>
              <input
                id="fullName"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="jw-input"
                placeholder="Alex Mercer"
              />
            </div>
            <div>
              <label htmlFor="email" className="block text-xs font-semibold mb-1.5">Email address</label>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="jw-input"
                placeholder="alex@company.com"
              />
            </div>
            <div>
              <label htmlFor="password" className="block text-xs font-semibold mb-1.5">
                Password <span className="font-normal text-[var(--color-foreground-muted)]">(min 8 chars)</span>
              </label>
              <input
                id="password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="jw-input"
                placeholder="••••••••"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="jw-btn-primary w-full py-2.5 text-sm inline-flex items-center justify-center gap-2"
            >
              {submitting ? "Creating workspace..." : "Create account"}
              {!submitting && <ArrowRight className="w-4 h-4" />}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-[var(--color-foreground-muted)]">
            Already registered?{" "}
            <Link href="/login" className="text-[var(--color-primary)] font-semibold hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
