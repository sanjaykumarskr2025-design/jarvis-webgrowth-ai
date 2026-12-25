"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  FileText,
  Gauge,
  Globe,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Radio,
  Search,
  SearchCheck,
  Settings,
  Shield,
  Sparkles,
  Sun,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/auth";
import { apiFetch, getAccessToken, WS_BASE } from "@/lib/api";
import type { Website } from "@/lib/types";
import { useTheme } from "./ThemeProvider";
import { useToast } from "../ui/toast";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Command Center", icon: LayoutDashboard },
  { href: "/websites", label: "My Websites", icon: Globe },
  { href: "/automation", label: "Browser Automation", icon: Bot },
  { href: "/simulation", label: "Traffic Simulation", icon: Gauge },
  { href: "/monitoring", label: "Live Monitoring", icon: Radio },
  { href: "/traffic", label: "Traffic Intelligence", icon: Activity },
  { href: "/seo", label: "SEO Intelligence", icon: SearchCheck },
  { href: "/ai-assistant", label: "AI Analysis", icon: Sparkles },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/notifications", label: "Notifications", icon: Bell },
  { href: "/settings", label: "Personal Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const { dark, toggle } = useTheme();
  const { pushToast } = useToast();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [websites, setWebsites] = useState<Website[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedSite, setSelectedSite] = useState("");
  const [dateRange, setDateRange] = useState("30");

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (!user) return;
    apiFetch<Array<{ is_read: boolean }>>("/notifications?unread_only=true")
      .then((list) => setUnreadCount(list.length))
      .catch(() => {});
    apiFetch<Website[]>("/websites")
      .then((list) => setWebsites(list))
      .catch(() => {});

    const token = getAccessToken();
    if (!token) return;
    let ws: WebSocket | null = null;
    try {
      ws = new WebSocket(`${WS_BASE}?token=${encodeURIComponent(token)}`);
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === "execution_updated") {
            pushToast(`Test ${data.status}: ${data.summary}`, data.status === "passed" ? "success" : "info");
            setUnreadCount((c) => c + 1);
          }
        } catch {
          // ignore malformed ws frame
        }
      };
    } catch {
      // websocket optional
    }
    return () => {
      if (ws) ws.close();
    };
  }, [user, pushToast]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim().toLowerCase();
    if (!q) return;
    const match = NAV_ITEMS.find((item) => item.label.toLowerCase().includes(q));
    if (match) {
      router.push(match.href);
      setSearchQuery("");
      return;
    }
    router.push("/websites");
  };

  if (loading || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--color-background)]">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#2563EB] text-white flex items-center justify-center font-bold shadow-sm">
            J
          </div>
          <div className="text-sm text-[var(--color-foreground-muted)]">Loading JARVIS WebGrowth AI...</div>
        </div>
      </div>
    );
  }

  const initials = (user.full_name || user.email || "U")
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  const navItems =
    user.role === "admin"
      ? [...NAV_ITEMS, { href: "/admin", label: "Admin", icon: Shield }]
      : NAV_ITEMS;

  const sidebarContent = (
    <div className="flex flex-col h-full bg-[var(--sidebar-bg)] text-[var(--sidebar-fg)] border-r border-white/5">
      <div className="px-5 py-4 h-16 flex items-center justify-between border-b border-white/10">
        <Link href="/dashboard" className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#2563EB] text-white flex items-center justify-center font-bold text-sm">
            J
          </div>
          <div>
            <div className="text-sm font-bold text-white tracking-tight leading-none">JARVIS</div>
            <div className="text-[11px] text-blue-200/80 leading-tight mt-0.5">WebGrowth AI</div>
          </div>
        </Link>
        <button
          aria-label="Close navigation"
          onClick={() => setMobileOpen(false)}
          className="lg:hidden text-slate-300 hover:text-white"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-0.5" aria-label="Main navigation">
        {navItems.map((item) => {
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          const Icon = item.icon;
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "relative flex items-center gap-3 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors",
                active
                  ? "bg-white/10 text-white"
                  : "text-slate-300/90 hover:bg-white/5 hover:text-white"
              )}
            >
              {active && (
                <span className="absolute left-0 top-1.5 bottom-1.5 w-0.5 rounded-r-full bg-[#3B82F6]" />
              )}
              <Icon className={cn("w-4 h-4 shrink-0", active && "text-[#60A5FA]")} />
              <span className="flex-1 truncate">{item.label}</span>
              {item.href === "/notifications" && unreadCount > 0 && (
                <span className="px-1.5 py-0.5 text-[10px] rounded-full bg-amber-500 text-slate-950 font-bold">
                  {unreadCount}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      <div className="p-3 border-t border-white/10">
        <div className="px-2.5 py-2 mb-1.5 rounded-lg bg-white/5 flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-[#2563EB]/30 border border-[#3B82F6]/40 text-white text-xs font-semibold flex items-center justify-center shrink-0">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-xs font-semibold text-white truncate">{user.full_name}</div>
            <div className="text-[10px] text-slate-400 uppercase tracking-wider">{user.role}</div>
          </div>
        </div>
        <button
          onClick={async () => {
            await logout();
            router.replace("/login");
          }}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium text-slate-300 hover:bg-white/5 hover:text-white transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[var(--color-background)] overflow-x-hidden">
      <aside className="hidden lg:block w-60 shrink-0 sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-50 w-64 h-full">{sidebarContent}</aside>
        </div>
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 h-16 bg-[var(--color-surface)]/90 backdrop-blur-md border-b border-[var(--color-border)] px-4 lg:px-7 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 flex-1 min-w-0">
            <button
              aria-label="Open navigation menu"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-lg hover:bg-[var(--color-surface-muted)]"
            >
              <Menu className="w-5 h-5" />
            </button>

            <form onSubmit={handleSearchSubmit} className="hidden sm:flex items-center relative max-w-xs w-full">
              <Search className="w-3.5 h-3.5 text-[var(--color-foreground-muted)] absolute left-3 pointer-events-none" />
              <input
                type="search"
                aria-label="Jump to module or website"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search modules..."
                className="jw-input pl-8 py-1.5 text-xs bg-[var(--color-background)]"
              />
            </form>

            {websites.length > 0 && (
              <select
                aria-label="Quick jump website"
                value={selectedSite}
                onChange={(e) => {
                  setSelectedSite(e.target.value);
                  if (e.target.value) router.push("/websites");
                }}
                className="hidden md:block jw-input w-auto py-1.5 text-xs max-w-[180px]"
              >
                <option value="">All websites ({websites.length})</option>
                {websites.map((w) => (
                  <option key={w.id} value={w.id}>{w.domain}</option>
                ))}
              </select>
            )}

            <select
              aria-label="Default analytics date range"
              value={dateRange}
              onChange={(e) => {
                setDateRange(e.target.value);
                router.push("/analytics");
              }}
              className="hidden xl:block jw-input w-auto py-1.5 text-xs"
            >
              <option value="7">Last 7 days</option>
              <option value="30">Last 30 days</option>
              <option value="90">Last 90 days</option>
            </select>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <button
              aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
              onClick={toggle}
              className="p-2 rounded-lg border border-[var(--color-border)] hover:bg-[var(--color-surface-muted)] text-[var(--color-foreground)] transition-colors"
            >
              {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </button>
            <Link
              href="/notifications"
              aria-label="Notifications"
              className="relative p-2 rounded-lg border border-[var(--color-border)] hover:bg-[var(--color-surface-muted)] text-[var(--color-foreground)] transition-colors"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-amber-500" />
              )}
            </Link>
            <Link
              href="/settings"
              aria-label="User profile settings"
              className="w-8 h-8 rounded-lg bg-[#EFF6FF] dark:bg-blue-950 border border-[var(--color-border)] text-[#2563EB] dark:text-blue-300 text-xs font-semibold flex items-center justify-center"
            >
              {initials}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8 max-w-7xl w-full mx-auto jw-reveal">{children}</main>
      </div>
    </div>
  );
}
