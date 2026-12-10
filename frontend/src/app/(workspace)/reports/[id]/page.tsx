"use client";

import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { Bookmark, ChevronDown, Download, ExternalLink } from "lucide-react";
import { Account, api, ApiError, depths, Format, Report } from "@/lib/api";

const newsTarget = 5;

function formatDate(value?: string | null) {
  const timestamp = Date.parse(value || "");
  return Number.isNaN(timestamp) ? "" : new Date(timestamp).toLocaleDateString(undefined, {
    day: "numeric", month: "short", year: "numeric", timeZone: "UTC",
  });
}

function isWebUrl(url: string) {
  return /^https?:\/\//i.test(url);
}

function Details({ title, children }: { title: string; children: React.ReactNode }) {
  return <details className="panel">
    <summary className="cursor-pointer font-semibold">{title}</summary>
    <div className="mt-4 space-y-3">{children}</div>
  </details>;
}

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<Report>();
  const [error, setError] = useState("");
  const [signIn, setSignIn] = useState(false);
  const [saving, setSaving] = useState(false);
  const [preferredFormat, setPreferredFormat] = useState<Format>("pdf");
  const [attempt, setAttempt] = useState(0);
  const sourcePanel = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    let alive = true;
    setReport(undefined);
    setError("");
    api<Report>(`/research/${id}/results`).then(value => { if (alive) setReport(value); }).catch(failure => {
      if (!alive) return;
      setError(failure.message);
      setSignIn(failure instanceof ApiError && failure.status === 401);
    });
    api<Account>("/account").then(value => { if (alive) setPreferredFormat(value.preferences.report_format); }).catch(() => {});
    return () => { alive = false; };
  }, [id, attempt]);

  useEffect(() => {
    if (!report || !/^#source-\d+$/.test(window.location.hash)) return;
    if (sourcePanel.current) sourcePanel.current.open = true;
    document.getElementById(window.location.hash.slice(1))?.scrollIntoView();
  }, [report]);

  if (!report) return <div className="desk-page"><p className={error ? "desk-error" : "panel"} role="status">
    {error || "Loading your report…"} {error && (signIn ?
      <Link className="underline" href={`/sign-in?return=/reports/${id}`}>Sign in</Link> :
      <button className="underline" onClick={() => setAttempt(value => value + 1)}>Try again</button>)}
  </p></div>;

  const current = report;
  const previousAppleReport = ["company", "brand"].includes(current.target_type)
    && /^apple(?: inc\.?)?$/i.test(current.target_name)
    && (current.target_name.toLowerCase() === "apple" || current.citations.some(source =>
      /^https?:\/\/[^/]+\.wikipedia\.org\/wiki\/Apple\/?$/i.test(source.url)));
  const researchAgain = `/research?${new URLSearchParams({
    target: current.target_name,
    ...(["company", "brand"].includes(current.target_type) ? { focus: "company" } : {}),
  })}`;

  function citations(urls: string[]) {
    return urls.map(url => {
      const index = current.citations.findIndex(item => item.url === url);
      if (index < 0) return null;
      return <a key={url} className="ml-1 text-xs font-semibold text-indigo-700 underline dark:text-indigo-300"
        href={`#source-${index + 1}`} aria-label={`Read source ${index + 1}`}
        onClick={() => { if (sourcePanel.current) sourcePanel.current.open = true; }}>[{index + 1}]</a>;
    });
  }

  async function toggleSaved() {
    setSaving(true);
    setError("");
    try {
      const change = await api<{ saved: boolean }>(`/research/${id}/saved`, "PUT", { saved: !current.saved });
      setReport(previous => previous && { ...previous, saved: change.saved });
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setSaving(false);
    }
  }

  if (previousAppleReport) return <div className="desk-page">
    <section className="panel max-w-2xl space-y-4">
      <h1 className="title">Apple Inc.</h1>
      <p>This older report may contain results for the wrong subject. Run the research again to get an Apple Inc. report.</p>
      <Link className="primary inline-block" href="/research?focus=company&target=Apple%20Inc.">Research Apple Inc.</Link>
    </section>
  </div>;

  const sentiment = current.sentiment_breakdown;
  const keyFindings = current.findings.filter(item => item.category === "overview" && item.text !== current.executive_summary);
  const marketContext = current.findings.filter(item => item.category === "market");
  const risks = current.findings.filter(item => item.category === "risk");
  const sector = current.findings.filter(item => item.category === "sector");
  const sectors = new Map<string, typeof sector>();
  for (const item of sector) {
    const name = item.sector || "Company-wide indicators";
    const group = sectors.get(name);
    if (group) group.push(item);
    else sectors.set(name, [item]);
  }
  const companyReport = ["company", "brand"].includes(current.target_type);
  const site = current.website_url && isWebUrl(current.website_url) ? current.website_url : null;
  const datedNews = current.recent_developments
    .flatMap(item => {
      const published = Date.parse(item.published_date || "");
      return Number.isNaN(published) ? [] : [{ item, published }];
    })
    .sort((a, b) => b.published - a.published);
  const undatedNews = current.recent_developments.filter(item => !formatDate(item.published_date));
  const downloads: [Format, string][] = [["pdf", "PDF"], ["markdown", "Markdown"]];
  if (preferredFormat === "json") downloads.unshift(["json", "JSON"]);
  if (preferredFormat === "markdown") downloads.reverse();
  const renderFinding = (item: Report["findings"][number], index: number) =>
    <li key={index}>
      <h3 className="font-medium">{item.title}{citations(item.source_urls)}</h3>
      {item.text !== item.title && <p className="muted mt-1 text-sm leading-relaxed">{item.text}</p>}
    </li>;
  const renderNews = (item: Report["recent_developments"][number], published?: number) =>
    <li key={item.url} className="space-y-1">
      <h3 className="font-medium">
        {isWebUrl(item.url) ? <a className="hover:underline" href={item.url} target="_blank" rel="noopener noreferrer">{item.title}</a> : item.title}
        {citations([item.url])}
      </h3>
      <p className="muted flex flex-wrap items-center gap-x-2 text-xs">
        <span>{item.source}</span>
        {published !== undefined && <time className="font-medium" dateTime={new Date(published).toISOString()}>
          {formatDate(item.published_date)}
        </time>}
      </p>
      {item.summary && item.summary !== item.title && <p className="muted text-sm leading-relaxed">{item.summary}</p>}
    </li>;

  return <div className="desk-page max-w-4xl">
    <header className="glass-panel space-y-4 rounded-3xl p-6 sm:p-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="muted mb-2 text-sm">{formatDate(current.generated_at_utc)}</p>
          <h1 className="title break-words">{current.target_name}</h1>
        </div>
        <div className="flex flex-wrap items-start gap-2">
          <button className="quiet inline-flex items-center gap-2" disabled={saving} aria-pressed={current.saved} onClick={toggleSaved}>
            <Bookmark size={16} fill={current.saved ? "currentColor" : "none"} />{current.saved ? "Saved" : "Save"}
          </button>
          <details className="relative">
            <summary className="quiet flex cursor-pointer list-none items-center gap-2"><Download size={16} /> Download <ChevronDown size={14} /></summary>
            <div className="panel absolute right-0 z-10 mt-1 w-36 space-y-3 p-3 shadow-lg">
              {downloads.map(([format, label]) => <a key={format} className="block text-sm hover:underline"
                href={`/api/v1/research/${id}/report?format=${format}`}>{label}</a>)}
            </div>
          </details>
        </div>
      </div>
      {site && <a className="muted inline-flex items-center gap-1 text-sm underline" href={site} target="_blank" rel="noopener noreferrer">Website <ExternalLink size={13} /></a>}
      {error && <p role="alert" className="desk-error">{error}</p>}
    </header>

    <section className="panel space-y-5" aria-labelledby="report-overview">
      <h2 id="report-overview" className="text-xl font-semibold">Overview</h2>
      <div className="space-y-3">
        <p className="max-w-3xl leading-relaxed">{current.executive_summary}{citations(current.summary_source_urls || [])}</p>
        <dl className="muted grid gap-3 rounded-xl bg-zinc-500/5 p-3 text-sm sm:grid-cols-[1fr_auto]">
          <div><dt className="font-medium">Research focus</dt><dd className="mt-1">{current.research_objective}</dd></div>
          <div><dt className="font-medium">Depth</dt><dd className="mt-1">{depths[current.depth]}</dd></div>
        </dl>
      </div>
      {keyFindings.length > 0 && <div className="space-y-3 border-t border-zinc-500/15 pt-4">
        <h3 className="font-semibold">Key findings</h3>
        <ul className="space-y-4">{keyFindings.map(renderFinding)}</ul>
      </div>}
      {keyFindings.length < 2 && datedNews.length > 0 && <div className="space-y-3 border-t border-zinc-500/15 pt-4">
        <h3 className="font-semibold">Recent highlights</h3>
        <ul className="space-y-3">{datedNews.slice(0, 2).map(({ item, published }) => renderNews(item, published))}</ul>
      </div>}
      {marketContext.length > 0 && <div className="space-y-3 border-t border-zinc-500/15 pt-4">
        <h3 className="font-semibold">Market context</h3>
        <ul className="space-y-4">{marketContext.map(renderFinding)}</ul>
      </div>}
    </section>

    <section className="panel space-y-4" aria-labelledby="report-news">
      <h2 id="report-news" className="text-xl font-semibold">Recent news</h2>
      {datedNews.length < newsTarget && <p className="muted text-sm">
        {datedNews.length === 0 ? "No relevant news with a publication date was available for this report."
          : `Found ${datedNews.length} dated ${datedNews.length === 1 ? "story" : "stories"} for this report.`}
      </p>}
      {datedNews.length > 0 && <ul className="divide-y divide-zinc-500/15 [&>li+li]:pt-3 [&>li:not(:last-child)]:pb-3">
        {datedNews.slice(0, newsTarget).map(({ item, published }) => renderNews(item, published))}
      </ul>}
      {datedNews.length > newsTarget && <details><summary className="muted cursor-pointer text-sm">More news</summary>
        <ul className="mt-3 space-y-3">{datedNews.slice(newsTarget).map(({ item, published }) => renderNews(item, published))}</ul>
      </details>}
      {undatedNews.length > 0 && <details><summary className="muted cursor-pointer text-sm">News without publication dates</summary>
        <ul className="mt-3 space-y-3">{undatedNews.map(item => renderNews(item))}</ul>
      </details>}
    </section>

    {(companyReport || sector.length > 0) && <section className="panel space-y-4" aria-labelledby="report-sector">
      <h2 id="report-sector" className="text-xl font-semibold">Sector performance</h2>
      {sector.length > 0 ? <>
        <p className="muted text-sm">Reported market position and operating indicators, with sources for each finding.</p>
        <div className="grid gap-3 sm:grid-cols-2">{Array.from(sectors, ([name, findings]) => (
          <div key={name} className="space-y-3 rounded-xl border border-zinc-500/15 bg-zinc-500/5 p-4">
            <h3 className="text-sm font-semibold">{name}</h3>
            <ul className="divide-y divide-zinc-500/15 [&>li+li]:pt-3 [&>li:not(:last-child)]:pb-3">
              {findings.map(renderFinding)}
            </ul>
          </div>
        ))}</div>
      </> : <p className="muted text-sm">The available sources did not establish how the company performed in its sector.</p>}
    </section>}

    {current.competitors.length > 0 && <Details title="Competitors">
      <ul className="space-y-3">{current.competitors.map(item => <li key={item.name}>
        <h3 className="font-medium">{item.name}{citations(item.source_urls)}</h3>
        {item.positioning !== "Insufficient evidence" && <p className="muted text-sm">{item.positioning}</p>}
      </li>)}</ul>
    </Details>}

    {sentiment.total_analyzed > 0 && <Details title="Customer feedback">
      <p className="muted text-sm">Based on {sentiment.total_analyzed} sampled items.</p>
      <dl className="grid grid-cols-3 gap-3 text-sm">
        {[["Positive", sentiment.positive_pct], ["Neutral", sentiment.neutral_pct], ["Negative", sentiment.negative_pct]].map(([label, value]) =>
          <div key={label}><dt className="muted">{label}</dt><dd className="font-semibold">{value}%</dd></div>)}
      </dl>
      {sentiment.themes?.length > 0 && <ul className="space-y-2 text-sm">{sentiment.themes.map((theme, index) =>
        <li key={index}>{theme.text}{citations(theme.source_urls)}</li>)}</ul>}
    </Details>}

    {(risks.length > 0 || current.market_opportunities.length > 0) && <Details title="More insights">
      <ul className="space-y-3">{risks.map(renderFinding)}
        {current.market_opportunities.map(item => <li key={item.title}>
          <h3 className="font-medium">{item.title}{citations(item.supporting_urls)}</h3>
          <p className="muted text-sm">Hypothesis · {item.rationale}</p>
        </li>)}
      </ul>
    </Details>}

    {(current.citations.length > 0 || current.evidence_limitations.length > 0) && <details ref={sourcePanel} className="panel">
      <summary className="cursor-pointer font-semibold">Sources and coverage{current.citations.length > 0 ? ` (${current.citations.length})` : ""}</summary>
      {current.partial && current.evidence_limitations.length > 0 && <ul className="muted mt-3 list-inside list-disc text-sm">
        {current.evidence_limitations.map(note => <li key={note}>{note}</li>)}</ul>}
      <ol className="mt-4 space-y-3">{current.citations.map((item, index) =>
        <li key={item.url} id={`source-${index + 1}`} className="scroll-mt-20 border-t border-zinc-500/15 pt-3 text-sm">
          <span className="mr-2 font-semibold">[{index + 1}]</span>
          {isWebUrl(item.url) ? <a className="font-medium underline" href={item.url} target="_blank" rel="noopener noreferrer">{item.title}</a> : item.title}
          <p className="muted mt-1 text-xs">{[item.source, formatDate(item.published_date)].filter(Boolean).join(" · ")}</p>
        </li>)}</ol>
    </details>}
    <Link href={researchAgain} className="muted inline-block text-sm underline">Research again</Link>
  </div>;
}
