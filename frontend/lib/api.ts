export type LeadIntent = "HIGH" | "MEDIUM" | "LOW" | null;

export type LeadItem = {
  id: string;
  email: string;
  content: string;
  company: string | null;
  intent: LeadIntent;
  score: number | null;
  recommended_action: string | null;
  created_at: string;
};

export type DashboardMetrics = {
  total_leads: number;
  high_intent_leads: number;
  conversion_rate_estimate: number;
  avg_score: number;
};

type LeadsResponse = {
  items: Array<{
    id: string;
    email: string;
    content: string;
    company: string | null;
    intent: LeadIntent;
    score: number | null;
    recommended_action: string | null;
    created_at: string;
  }>;
};

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export const fallbackLeads: LeadItem[] = [
  {
    id: "fallback-1",
    email: "alice@northstar.io",
    content: "Urgent request for rollout pricing across three teams.",
    company: "Northstar",
    intent: "HIGH",
    score: 95,
    recommended_action: "Contact immediately",
    created_at: new Date(Date.now() - 1000 * 60 * 8).toISOString()
  },
  {
    id: "fallback-2",
    email: "procurement@acme.co",
    content: "We are reviewing vendors and need budget estimates for Q3.",
    company: "Acme",
    intent: "MEDIUM",
    score: 60,
    recommended_action: "Follow up",
    created_at: new Date(Date.now() - 1000 * 60 * 32).toISOString()
  },
  {
    id: "fallback-3",
    email: "founder@fieldgreen.dev",
    content: "Interested in learning more about your product.",
    company: "Fieldgreen",
    intent: "LOW",
    score: 20,
    recommended_action: "Nurture / ignore",
    created_at: new Date(Date.now() - 1000 * 60 * 74).toISOString()
  }
];

export const fallbackActivity = [
  {
    id: "activity-1",
    title: "Fallback activity loaded",
    timestamp: "Just now",
    detail: "The dashboard is ready even if the backend is still warming up."
  },
  {
    id: "activity-2",
    title: "Lead scoring active",
    timestamp: "5m ago",
    detail: "Incoming leads continue to be classified with deterministic rules."
  }
];

export const fallbackMetrics: DashboardMetrics = {
  total_leads: 24,
  high_intent_leads: 7,
  conversion_rate_estimate: 29.17,
  avg_score: 58.33
};

export async function fetchLeads(intentFilter: "ALL" | "HIGH" | "MEDIUM" | "LOW") {
  const url = new URL("/leads", API_BASE_URL);
  if (intentFilter !== "ALL") {
    url.searchParams.set("intent", intentFilter);
  }
  url.searchParams.set("limit", "50");

  const response = await fetch(url.toString(), {
    method: "GET",
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Failed to fetch leads: ${response.status}`);
  }

  const data = (await response.json()) as LeadsResponse;
  return data.items;
}

export async function fetchMetrics() {
  const url = new URL("/metrics", API_BASE_URL);
  const response = await fetch(url.toString(), {
    method: "GET",
    cache: "no-store"
  });

  if (!response.ok) {
    throw new Error(`Failed to fetch metrics: ${response.status}`);
  }

  return (await response.json()) as DashboardMetrics;
}
