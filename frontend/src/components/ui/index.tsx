"use client";

import React from "react";
import Link from "next/link";
import { ChevronRight, X } from "lucide-react";
import { cn } from "@/lib/utils";

export function Badge({
  children,
  variant = "neutral",
  className,
}: {
  children: React.ReactNode;
  variant?: "royal" | "success" | "warning" | "danger" | "neutral" | "test";
  className?: string;
}) {
  const styles: Record<string, string> = {
    royal: "bg-[#EFF6FF] text-[#1D4ED8] dark:bg-blue-950/70 dark:text-blue-200 border-blue-200 dark:border-blue-800",
    success: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-200 border-emerald-200 dark:border-emerald-800",
    warning: "bg-amber-50 text-amber-800 dark:bg-amber-950/70 dark:text-amber-200 border-amber-200 dark:border-amber-800",
    danger: "bg-red-50 text-red-700 dark:bg-red-950/70 dark:text-red-200 border-red-200 dark:border-red-800",
    neutral: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-200 border-slate-200 dark:border-slate-700",
    test: "bg-amber-100 text-amber-900 dark:bg-amber-900/50 dark:text-amber-100 border-amber-300 dark:border-amber-700 font-semibold",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-medium rounded-full border whitespace-nowrap",
        styles[variant],
        className
      )}
    >
      {children}
    </span>
  );
}

export function StatCard({
  label,
  value,
  sublabel,
  icon,
  badge,
  accent = "royal",
}: {
  label: string;
  value: string | number;
  sublabel?: string;
  icon?: React.ReactNode;
  badge?: React.ReactNode;
  accent?: "royal" | "success" | "amber";
}) {
  const iconStyles = {
    royal: "bg-[#EFF6FF] text-[#2563EB] dark:bg-blue-950/80 dark:text-blue-300 border-blue-100 dark:border-blue-900",
    success: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/80 dark:text-emerald-300 border-emerald-100 dark:border-emerald-900",
    amber: "bg-amber-50 text-amber-700 dark:bg-amber-950/80 dark:text-amber-300 border-amber-200 dark:border-amber-900",
  };
  return (
    <div className="jw-card jw-card-interactive p-5 flex flex-col gap-3">
      <div className="flex items-start justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-[var(--color-foreground-muted)]">
          {label}
        </span>
        {icon && (
          <span className={cn("w-8 h-8 rounded-lg border flex items-center justify-center shrink-0", iconStyles[accent])}>
            {icon}
          </span>
        )}
      </div>
      <div className="flex items-baseline gap-2.5 flex-wrap">
        <span className="text-[28px] font-bold tracking-tight tabular-nums leading-none text-[var(--color-foreground)]">
          {value}
        </span>
        {badge}
      </div>
      {sublabel && (
        <span className="text-xs text-[var(--color-foreground-muted)]">{sublabel}</span>
      )}
    </div>
  );
}

export function Breadcrumbs({ items }: { items: Array<{ label: string; href?: string }> }) {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-[var(--color-foreground-muted)] mb-3">
      {items.map((item, idx) => (
        <React.Fragment key={item.label}>
          {idx > 0 && <ChevronRight className="w-3.5 h-3.5 opacity-60" />}
          {item.href ? (
            <Link href={item.href} className="hover:text-[var(--color-primary)] transition-colors">
              {item.label}
            </Link>
          ) : (
            <span className="text-[var(--color-foreground)] font-medium">{item.label}</span>
          )}
        </React.Fragment>
      ))}
    </nav>
  );
}

export function Tabs<T extends string>({
  items,
  value,
  onChange,
}: {
  items: Array<{ value: T; label: string }>;
  value: T;
  onChange: (val: T) => void;
}) {
  return (
    <div
      role="tablist"
      className="inline-flex items-center p-1 rounded-lg bg-[var(--color-surface-muted)] border border-[var(--color-border)] gap-0.5"
    >
      {items.map((item) => {
        const active = item.value === value;
        return (
          <button
            key={item.value}
            role="tab"
            aria-selected={active}
            type="button"
            onClick={() => onChange(item.value)}
            className={cn(
              "px-3 py-1.5 text-xs font-medium rounded-md transition-all",
              active
                ? "bg-[var(--color-surface)] text-[var(--color-foreground)] shadow-xs"
                : "text-[var(--color-foreground-muted)] hover:text-[var(--color-foreground)]"
            )}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}

export function Modal({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  if (!open) return null;
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={title}
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
    >
      <div className="fixed inset-0 bg-black/45 backdrop-blur-xs" onClick={onClose} />
      <div className="relative z-10 w-full max-w-lg jw-card p-6 shadow-xl jw-reveal">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-semibold">{title}</h2>
          <button
            aria-label="Close modal"
            onClick={onClose}
            className="p-1 rounded-md text-[var(--color-foreground-muted)] hover:bg-[var(--color-surface-muted)]"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={cn("animate-pulse rounded-xl bg-[var(--color-surface-muted)]", className)}
    />
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="jw-card p-12 text-center flex flex-col items-center justify-center gap-3">
      <div className="w-12 h-12 rounded-xl bg-[var(--color-primary-soft)] text-[var(--color-primary)] flex items-center justify-center border border-[var(--color-border)]">
        {icon}
      </div>
      <h3 className="text-base font-semibold text-[var(--color-foreground)]">{title}</h3>
      <p className="text-sm text-[var(--color-foreground-muted)] max-w-md leading-relaxed">{description}</p>
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div
      role="alert"
      className="rounded-lg border border-red-200 bg-red-50 dark:bg-red-950/40 dark:border-red-900 p-4 flex items-center justify-between gap-3 text-sm text-red-700 dark:text-red-200"
    >
      <span>{message}</span>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-3 py-1 rounded-md border border-red-300 dark:border-red-700 text-xs font-semibold hover:bg-red-100 dark:hover:bg-red-900/40"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function PageHeader({
  title,
  description,
  breadcrumb,
  actions,
}: {
  title: string;
  description: string;
  breadcrumb?: Array<{ label: string; href?: string }>;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6">
      {breadcrumb && <Breadcrumbs items={breadcrumb} />}
      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--color-foreground)]">
            {title}
          </h1>
          <p className="text-sm text-[var(--color-foreground-muted)] mt-1">{description}</p>
        </div>
        {actions && <div className="flex items-center gap-2 flex-wrap">{actions}</div>}
      </div>
    </div>
  );
}
