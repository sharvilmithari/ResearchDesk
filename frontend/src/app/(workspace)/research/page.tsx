"use client";

import { FormEvent, Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowRight, Search } from "lucide-react";
import { Account, ApiError, api, categories, Depth, depths, Focus, Job, Language, languages } from "@/lib/api";

const descriptions: Record<Depth, string> = {
  quick: "A concise overview with essential findings.",
  standard: "Company, competitor and market analysis.",
  deep: "Extended investigation with additional evidence.",
};

function Workspace() {
  const router = useRouter();
  const params = useSearchParams();
  const selection = params.get("focus");
  const focus: Focus = selection && Object.hasOwn(categories, selection) ? selection as Focus : "company";
  const [target, setTarget] = useState(params.get("target") || "");
  const [objective, setObjective] = useState("");
  const [depth, setDepth] = useState<Depth>("standard");
  const [region, setRegion] = useState("");
  const [time, setTime] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [signIn, setSignIn] = useState(false);

  useEffect(() => {
    let active = true;
    api<Account>("/account").then(({ preferences }) => {
      if (!active) return;
      setDepth(preferences.depth);
      setRegion(preferences.region);
      setLanguage(preferences.language);
    }).catch(() => {});
    return () => { active = false; };
  }, []);

  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting || !target.trim()) return;
    setSubmitting(true);
    setError("");
    setSignIn(false);
    const value = target.trim();
    let website: URL | undefined;
    if (/^(https?:\/\/|www\.)/i.test(value) || /^[a-z0-9-]+(?:\.[a-z0-9-]+)+$/i.test(value)) {
      try { website = new URL(value.startsWith("http") ? value : `https://${value}`); } catch {}
    }
    try {
      const job = await api<Job>("/research/start", "POST", {
        target_name: website?.hostname.replace(/^www\./, "") || value, website_url: website?.href,
        target_type: { company: "company", competitors: "company", market: "industry",
          customers: "brand", comparison: "product", startup: "startup_idea" }[focus],
        focus, objective: objective || null, depth, region, language, time_range: time ? Number(time) : null,
      });
      router.push(`/research/${job.run_id}`);
    } catch (failure) {
      setError((failure as Error).message);
      setSignIn(failure instanceof ApiError && failure.status === 401);
      setSubmitting(false);
    }
  }

  return <div className="desk-page">
    <header className="mt-4 max-w-3xl">
      <h1 className="title">What would you like to research?</h1>
      <p className="muted mt-3">Explore companies, discover competitors, understand markets and uncover new opportunities with AI-powered research.</p>
    </header>
    <form className="glass-panel space-y-6 rounded-3xl p-5 sm:p-8" onSubmit={start}>
      <div className="flex flex-wrap items-end gap-3">
        <label className="min-w-[15rem] flex-1 text-sm font-medium">Research topic
          <span className="relative mt-2 block"><Search size={18} className="absolute left-3 top-3 text-zinc-500" />
            <input name="target" className="field pl-10" placeholder="Enter a company, product, website or research topic..." required maxLength={200} value={target} onChange={event => setTarget(event.target.value)} />
          </span>
        </label>
        <button className="primary inline-flex items-center gap-2" disabled={submitting}>{submitting ? "Starting…" : "Start Research"} <ArrowRight size={17} /></button>
      </div>
      {error && <p className="desk-error" role="alert">{error} {signIn && <Link className="ml-2 underline" href={`/sign-in?return=${encodeURIComponent(`/research?focus=${focus}&target=${encodeURIComponent(target)}`)}`}>Sign in or create an account</Link>}</p>}
      <fieldset>
        <legend className="mb-3 text-sm font-semibold">Research objective</legend>
        <div className="flex flex-wrap gap-2">
          {(Object.entries(categories) as [Focus, string][]).map(([key, label]) =>
            <button key={key} type="button" className={focus === key ? "primary" : "quiet"} aria-pressed={focus === key}
              onClick={() => router.replace(`/research?focus=${key}`, { scroll: false })}>{label}</button>)}
        </div>
      </fieldset>
      <fieldset>
        <legend className="mb-3 text-sm font-semibold">Research depth</legend>
        <div className="grid gap-3 sm:grid-cols-3">
          {(Object.entries(depths) as [Depth, string][]).map(([key, label]) =>
            <label key={key} className={`cursor-pointer rounded-xl border p-4 text-sm ${depth === key ? "border-indigo-500" : "border-zinc-500/25"}`}>
              <input type="radio" name="depth" checked={depth === key} onChange={() => setDepth(key)} className="mr-2 accent-indigo-600" />
              <strong>{label}</strong><span className="muted mt-2 block">{descriptions[key]}</span>
            </label>)}
        </div>
      </fieldset>
      <details className="border-t border-zinc-500/20 pt-4">
        <summary className="cursor-pointer text-sm font-semibold">Optional details</summary>
        <label className="mt-4 block text-sm font-medium">Specific questions
          <textarea className="field mt-2" rows={2} maxLength={1000} value={objective} onChange={event => setObjective(event.target.value)} />
        </label>
        <div className="mt-4 grid gap-4 sm:grid-cols-3">
          <label className="text-sm">Geographic region<input className="field mt-2" placeholder="Any region" maxLength={80} value={region} onChange={e => setRegion(e.target.value)} /></label>
          <label className="text-sm">Time range<select className="field mt-2" value={time} onChange={e => setTime(e.target.value)}>
            <option value="">Any time</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option><option value="365">Last year</option>
          </select></label>
          <label className="text-sm">Preferred language<select className="field mt-2" value={language} onChange={e => setLanguage(e.target.value as Language)}>
            {Object.entries(languages).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select></label>
        </div>
      </details>
    </form>
  </div>;
}

export default function Page() {
  return <Suspense fallback={<div className="desk-page" aria-busy="true">Loading workspace…</div>}><Workspace /></Suspense>;
}
