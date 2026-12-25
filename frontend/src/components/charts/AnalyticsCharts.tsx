"use client";

import React from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const COLORS = ["#2563EB", "#3B82F6", "#059669", "#D97706", "#64748B", "#7C3AED"];

export function TrafficTrendChart({
  data,
}: {
  data: Array<{
    date: string;
    genuine_visitors: number;
    conversions: number;
    automated_test_events: number;
  }>;
}) {
  if (!data.length) {
    return (
      <div className="h-64 flex items-center justify-center text-sm text-[var(--color-foreground-muted)]">
        No trend data recorded yet for this period.
      </div>
    );
  }
  return (
    <div className="h-72 w-full" aria-label="Visitor trends and isolated test traffic chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} stroke="var(--color-foreground-muted)" />
          <YAxis tick={{ fontSize: 12 }} stroke="var(--color-foreground-muted)" allowDecimals={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--color-surface)",
              borderColor: "var(--color-border)",
              borderRadius: "8px",
              fontSize: "12px",
            }}
          />
          <Legend />
          <Area
            type="monotone"
            dataKey="genuine_visitors"
            name="Genuine Visitors"
            stroke="#2563EB"
            fill="#3B82F6"
            fillOpacity={0.14}
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="conversions"
            name="Conversions"
            stroke="#059669"
            fill="#10B981"
            fillOpacity={0.12}
            strokeWidth={2}
          />
          <Area
            type="monotone"
            dataKey="automated_test_events"
            name="Test Traffic (Isolated)"
            stroke="#D97706"
            fill="#F59E0B"
            fillOpacity={0.1}
            strokeWidth={2}
            strokeDasharray="4 4"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ConversionLineChart({
  data,
}: {
  data: Array<{ date: string; conversions: number; genuine_visitors: number }>;
}) {
  if (!data.length) {
    return (
      <div className="h-56 flex items-center justify-center text-sm text-[var(--color-foreground-muted)]">
        No conversion trend data yet.
      </div>
    );
  }
  return (
    <div className="h-56 w-full" aria-label="Conversion trend line chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
          <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="var(--color-foreground-muted)" />
          <YAxis tick={{ fontSize: 11 }} stroke="var(--color-foreground-muted)" allowDecimals={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--color-surface)",
              borderColor: "var(--color-border)",
              borderRadius: "8px",
              fontSize: "12px",
            }}
          />
          <Legend />
          <Line type="monotone" dataKey="conversions" name="Conversions" stroke="#059669" strokeWidth={2} dot={{ r: 3 }} />
          <Line type="monotone" dataKey="genuine_visitors" name="Genuine Visitors" stroke="#2563EB" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function BreakdownPieChart({
  data,
  emptyLabel = "No data yet",
}: {
  data: Array<{ name: string; value: number }>;
  emptyLabel?: string;
}) {
  if (!data.length) {
    return (
      <div className="h-56 flex items-center justify-center text-sm text-[var(--color-foreground-muted)]">
        {emptyLabel}
      </div>
    );
  }
  return (
    <div className="h-56 w-full" aria-label="Breakdown donut chart">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            innerRadius={48}
            outerRadius={76}
            paddingAngle={2}
          >
            {data.map((_, idx) => (
              <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--color-surface)",
              borderColor: "var(--color-border)",
              borderRadius: "8px",
              fontSize: "12px",
            }}
          />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export function SimpleBarChart({
  data,
  dataKey = "value",
  nameKey = "name",
}: {
  data: Array<Record<string, string | number>>;
  dataKey?: string;
  nameKey?: string;
}) {
  if (!data.length) {
    return (
      <div className="h-56 flex items-center justify-center text-sm text-[var(--color-foreground-muted)]">
        No data available yet.
      </div>
    );
  }
  return (
    <div className="h-56 w-full" aria-label="Bar chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
          <XAxis dataKey={nameKey} tick={{ fontSize: 11 }} stroke="var(--color-foreground-muted)" />
          <YAxis tick={{ fontSize: 11 }} stroke="var(--color-foreground-muted)" allowDecimals={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--color-surface)",
              borderColor: "var(--color-border)",
              borderRadius: "8px",
              fontSize: "12px",
            }}
          />
          <Bar dataKey={dataKey} fill="#2563EB" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function ConversionFunnel({
  genuine,
  engaged,
  conversions,
}: {
  genuine: number;
  engaged: number;
  conversions: number;
}) {
  const maxVal = Math.max(1, genuine);
  const stages = [
    { label: "Genuine Visitors", value: genuine, color: "#2563EB" },
    { label: "Likely Human / Qualified", value: engaged, color: "#3B82F6" },
    { label: "Conversions", value: conversions, color: "#059669" },
  ];
  return (
    <div className="space-y-4">
      {stages.map((s) => {
        const pct = Math.round((s.value / maxVal) * 100);
        return (
          <div key={s.label}>
            <div className="flex items-center justify-between text-xs mb-1.5">
              <span className="font-medium text-[var(--color-foreground)]">{s.label}</span>
              <span className="tabular-nums text-[var(--color-foreground-muted)]">
                {s.value} ({genuine ? pct : 0}%)
              </span>
            </div>
            <div className="h-3 rounded-full bg-[var(--color-surface-muted)] overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-300"
                style={{ width: `${genuine ? Math.max(2, pct) : 0}%`, backgroundColor: s.color }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
