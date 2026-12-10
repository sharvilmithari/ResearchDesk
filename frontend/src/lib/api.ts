export type Depth = "quick" | "standard" | "deep";
export type Language = "en" | "hi" | "es" | "fr" | "de" | "pt";
export type Focus = "company" | "competitors" | "market" | "customers" | "comparison" | "startup";
export type Format = "pdf" | "markdown" | "json";
export const languages: Record<Language, string> = { en: "English", hi: "Hindi", es: "Spanish", fr: "French", de: "German", pt: "Portuguese" };
export const depths: Record<Depth, string> = { quick: "Quick Research", standard: "Detailed Research", deep: "Deep Research" };
export const categories: Record<Focus, string> = {
  company: "Company Research", competitors: "Competitor Analysis", market: "Market Intelligence",
  customers: "Customer Sentiment", comparison: "Product Comparison", startup: "Startup Idea Validation",
};

export interface Preferences {
  display_name: string;
  theme: "light" | "dark" | "system";
  depth: Depth;
  region: string;
  language: Language;
  report_format: Format;
}
export interface Account { email: string; preferences: Preferences }
export type Status = "queued" | "running" | "cancelling" | "cancelled" | "failed" | "completed";
export interface Job {
  run_id: string;
  status: Status;
  progress_step: string;
  target_name: string;
  depth: Depth;
  created_at: string;
  updated_at: string;
  sources_discovered: number;
  companies_identified: number;
  error_message?: string | null;
}
export interface HistoryItem extends Job { saved: boolean; target_type: string }
export interface Source {
  title: string;
  url: string;
  source: string;
  published_date?: string | null;
  retrieval_timestamp?: string | null;
  excerpt: string;
  query_category: string;
}
export interface Report {
  target_name: string;
  target_type: string;
  depth: Depth;
  generated_at_utc: string;
  research_objective: string;
  executive_summary: string;
  summary_source_urls: string[];
  website_url?: string | null;
  company_profile: Record<string, string | number>;
  partial: boolean;
  saved: boolean;
  findings: { title: string; text: string; category: string; sector?: string | null; source_urls: string[] }[];
  competitors: { name: string; positioning: string; pricing: string; target_audience: string; product_features: string[];
    strengths: string[]; weaknesses: string[]; customer_sentiment: string; source_urls: string[] }[];
  market_opportunities: { title: string; rationale: string; supporting_urls: string[] }[];
  recent_developments: { title: string; url: string; source: string; published_date?: string | null; summary?: string }[];
  sentiment_breakdown: {
    positive_pct: number; neutral_pct: number; negative_pct: number; total_analyzed: number;
    praised_features: string[]; recurring_complaints: string[]; customer_needs: string[];
    themes: { label: "praise" | "complaint" | "need"; text: string; sample_count: number; source_urls: string[] }[];
    theme_sources: Record<string, string>; sample_urls: string[];
  };
  evidence_limitations: string[];
  citations: Source[];
}

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method, cache: "no-store", credentials: "same-origin",
      headers: body === undefined ? {} : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("ResearchDesk is temporarily unavailable. Please try again.", 0);
  }
  if (!response.ok) {
    const payload = await response.json().catch(() => null);
    const message = response.status < 500 && typeof payload?.detail === "string"
      ? payload.detail : "ResearchDesk is temporarily unavailable. Please try again.";
    throw new ApiError(message, response.status);
  }
  return response.status === 204 ? undefined as T : response.json();
}

export function applyTheme(theme: Preferences["theme"]) {
  document.documentElement.classList.toggle("dark",
    theme === "dark" || (theme === "system" && window.matchMedia("(prefers-color-scheme: dark)").matches));
  localStorage.setItem("researchdesk_theme", theme);
}
