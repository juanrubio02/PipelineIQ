"use client";

import { useEffect, useMemo, useState } from "react";

import { ActionBadge, getDisplayAction } from "@/components/action-badge";
import { IntentBadge } from "@/components/intent-badge";
import {
  fallbackActivity,
  fallbackLeads,
  fallbackMetrics,
  fetchLeads,
  fetchMetrics,
  type DashboardMetrics,
  type LeadItem
} from "@/lib/api";

type IntentFilter = "ALL" | "HIGH" | "MEDIUM" | "LOW";

const POLL_INTERVAL_MS = 7000;

export function DashboardShell() {
  const [intentFilter, setIntentFilter] = useState<IntentFilter>("ALL");
  const [leads, setLeads] = useState<LeadItem[]>(fallbackLeads);
  const [metrics, setMetrics] = useState<DashboardMetrics>(fallbackMetrics);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      try {
        const [leadData, metricsData] = await Promise.all([
          fetchLeads(intentFilter),
          fetchMetrics()
        ]);
        if (cancelled) {
          return;
        }

        setLeads(leadData.length > 0 ? leadData : fallbackLeads);
        setMetrics(metricsData);
        setError(null);
        setLastUpdated(new Date().toLocaleTimeString());
      } catch {
        if (cancelled) {
          return;
        }

        setLeads(fallbackLeads);
        setMetrics(fallbackMetrics);
        setError("Live lead data is unavailable. Showing fallback data.");
        setLastUpdated(new Date().toLocaleTimeString());
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void load();
    const interval = window.setInterval(() => {
      void load();
    }, POLL_INTERVAL_MS);

    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [intentFilter]);

  const activityItems = useMemo(() => {
    if (leads.length === 0) {
      return fallbackActivity;
    }

    return leads.slice(0, 5).map((lead) => ({
      id: lead.id,
      title: `Lead from ${lead.company ?? lead.email} → recommended: ${getDisplayAction(
        lead.recommended_action as "Contact immediately" | "Follow up" | "Nurture / ignore" | null
      )}`,
      timestamp: formatRelativeTime(lead.created_at),
      detail: `${lead.email} entered the pipeline with score ${lead.score ?? "N/A"}.`
    }));
  }, [leads]);

  const summary = useMemo(() => {
    const medium = leads.filter((lead) => lead.intent === "MEDIUM").length;
    const low = leads.filter((lead) => lead.intent === "LOW").length;

    return {
      total: metrics.total_leads,
      high: metrics.high_intent_leads,
      medium,
      low
    };
  }, [leads, metrics]);

  return (
    <main className="min-h-screen px-4 py-8 sm:px-6 lg:px-10">
      <div className="mx-auto flex max-w-7xl flex-col gap-6">
        <section className="rounded-2xl border border-slate-200 bg-white/90 p-6 shadow-panel backdrop-blur">
          <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
            <div className="space-y-2">
              <p className="text-sm font-medium uppercase tracking-[0.16em] text-slate-500">
                PipelineIQ
              </p>
              <h1 className="text-3xl font-semibold tracking-tight text-slate-950">
                Lead Operations Dashboard
              </h1>
              <p className="max-w-2xl text-sm text-slate-600">
                A live view of incoming leads, scoring decisions, and recent activity across the pipeline.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <MetricCard label="Total Leads" value={String(summary.total)} />
              <MetricCard label="High Intent" value={String(summary.high)} tone="red" />
              <MetricCard label="Medium Intent" value={String(summary.medium)} tone="yellow" />
              <MetricCard label="Low Intent" value={String(summary.low)} tone="green" />
            </div>
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white/90 p-6 shadow-panel backdrop-blur">
          <div className="mb-5">
            <h2 className="text-lg font-semibold text-slate-950">Performance Overview</h2>
            <p className="text-sm text-slate-500">
              Business-facing pipeline health based on current lead flow and scoring quality.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <BusinessMetricCard
              label="Total Leads"
              value={String(metrics.total_leads)}
              detail="All captured leads in the system"
            />
            <BusinessMetricCard
              label="High Intent %"
              value={`${metrics.conversion_rate_estimate.toFixed(2)}%`}
              detail={`${metrics.high_intent_leads} high intent leads identified`}
              tone="red"
            />
            <BusinessMetricCard
              label="Avg Score"
              value={metrics.avg_score.toFixed(2)}
              detail="Average lead score across the pipeline"
              tone="blue"
            />
          </div>
        </section>

        <section className="grid gap-6 xl:grid-cols-[minmax(0,2.1fr)_minmax(320px,0.9fr)]">
          <div className="rounded-2xl border border-slate-200 bg-white/90 shadow-panel backdrop-blur">
            <div className="flex flex-col gap-4 border-b border-slate-200 px-6 py-5 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-lg font-semibold text-slate-950">Leads</h2>
                <p className="text-sm text-slate-500">
                  Auto-refreshes every 7 seconds{lastUpdated ? ` • Updated ${lastUpdated}` : ""}.
                </p>
              </div>

              <div className="flex flex-wrap gap-2">
                {(["ALL", "HIGH", "MEDIUM", "LOW"] as const).map((filter) => (
                  <button
                    key={filter}
                    type="button"
                    onClick={() => setIntentFilter(filter)}
                    className={`min-w-20 rounded-full px-3 py-2 text-sm font-medium transition ${
                      intentFilter === filter
                        ? "bg-slate-900 text-white"
                        : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                    }`}
                  >
                    {filter}
                  </button>
                ))}
              </div>
            </div>

            <div className="px-6 py-4">
              {loading ? (
                <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-4 py-10 text-center text-sm text-slate-500">
                  Loading dashboard data...
                </div>
              ) : (
                <>
                  {error ? (
                    <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-700">
                      {error}
                    </div>
                  ) : null}

                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-sm">
                      <thead>
                        <tr className="text-left text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
                          <th className="pb-3 pr-4">Email</th>
                          <th className="pb-3 pr-4">Company</th>
                          <th className="pb-3 pr-4">Intent</th>
                          <th className="pb-3 pr-4">Action</th>
                          <th className="pb-3 pr-4">Score</th>
                          <th className="pb-3">Created</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {leads.map((lead) => (
                          <tr key={lead.id} className="align-top">
                            <td className="py-4 pr-4">
                              <div className="font-medium text-slate-900">{lead.email}</div>
                              <div className="mt-1 line-clamp-2 max-w-md text-xs text-slate-500">
                                {lead.content}
                              </div>
                            </td>
                            <td className="py-4 pr-4 text-slate-600">{lead.company ?? "Unknown"}</td>
                            <td className="py-4 pr-4">
                              <IntentBadge intent={lead.intent} />
                            </td>
                            <td className="py-4 pr-4">
                              <ActionBadge
                                action={
                                  lead.recommended_action as
                                    | "Contact immediately"
                                    | "Follow up"
                                    | "Nurture / ignore"
                                    | null
                                }
                              />
                            </td>
                            <td className="py-4 pr-4 font-medium text-slate-800">
                              {lead.score ?? "N/A"}
                            </td>
                            <td className="py-4 text-slate-500">{formatDateTime(lead.created_at)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          </div>

          <aside className="rounded-2xl border border-slate-200 bg-white/90 shadow-panel backdrop-blur">
            <div className="border-b border-slate-200 px-6 py-5">
              <h2 className="text-lg font-semibold text-slate-950">Recent Activity</h2>
              <p className="text-sm text-slate-500">Quick context for what the pipeline is doing right now.</p>
            </div>
            <div className="flex flex-col gap-4 px-6 py-5">
              {activityItems.map((item) => (
                <div key={item.id} className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-4">
                  <div className="flex items-start justify-between gap-3">
                    <p className="text-sm font-semibold text-slate-900">{item.title}</p>
                    <span className="whitespace-nowrap text-xs text-slate-500">{item.timestamp}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-600">{item.detail}</p>
                </div>
              ))}
            </div>
          </aside>
        </section>
      </div>
    </main>
  );
}

function MetricCard({
  label,
  value,
  tone = "slate"
}: {
  label: string;
  value: string;
  tone?: "slate" | "red" | "yellow" | "green";
}) {
  const toneStyles = {
    slate: "bg-slate-50 text-slate-700",
    red: "bg-red-50 text-red-700",
    yellow: "bg-yellow-50 text-yellow-700",
    green: "bg-green-50 text-green-700"
  };

  return (
    <div className={`rounded-xl px-4 py-3 ${toneStyles[tone]}`}>
      <div className="text-xs font-semibold uppercase tracking-[0.12em]">{label}</div>
      <div className="mt-2 text-2xl font-semibold">{value}</div>
    </div>
  );
}

function BusinessMetricCard({
  label,
  value,
  detail,
  tone = "slate"
}: {
  label: string;
  value: string;
  detail: string;
  tone?: "slate" | "red" | "blue";
}) {
  const toneStyles = {
    slate: "border-slate-200 bg-slate-50 text-slate-900",
    red: "border-red-200 bg-red-50 text-red-900",
    blue: "border-blue-200 bg-blue-50 text-blue-900"
  };

  return (
    <div className={`rounded-xl border px-5 py-4 ${toneStyles[tone]}`}>
      <div className="text-xs font-semibold uppercase tracking-[0.12em]">{label}</div>
      <div className="mt-3 text-3xl font-semibold tracking-tight">{value}</div>
      <div className="mt-2 text-sm opacity-80">{detail}</div>
    </div>
  );
}

function formatDateTime(value: string) {
  return new Date(value).toLocaleString([], {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  });
}

function formatRelativeTime(value: string) {
  const diffMs = Date.now() - new Date(value).getTime();
  const diffMinutes = Math.max(1, Math.round(diffMs / 60000));

  if (diffMinutes < 60) {
    return `${diffMinutes}m ago`;
  }

  const diffHours = Math.round(diffMinutes / 60);
  if (diffHours < 24) {
    return `${diffHours}h ago`;
  }

  const diffDays = Math.round(diffHours / 24);
  return `${diffDays}d ago`;
}
