"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, ApiError, depths, HistoryItem } from "@/lib/api";

const libraryViews = {
  history: {
    title: "Research History",
    description: "Reopen reports and follow your active research.",
    emptyMessage: "Your research sessions will appear here.",
    path: "/history",
  },
  saved: {
    title: "Saved Reports",
    description: "Reports you’ve saved for quick access.",
    emptyMessage: "Open a completed report and select Save to add it here.",
    path: "/reports",
  },
  past: {
    title: "Past Reports",
    description: "Find and reopen your completed research reports.",
    emptyMessage: "Completed reports will appear here after you run research.",
    path: "/account/reports",
  },
};

export default function ResearchLibrary({ view = "history" }: { view?: keyof typeof libraryViews }) {
  const [items, setItems] = useState<HistoryItem[]>();
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [signedOut, setSignedOut] = useState(false);
  const [deleting, setDeleting] = useState("");
  const [refresh, setRefresh] = useState(0);
  useEffect(() => {
    let active = true;
    setError("");
    api<HistoryItem[]>("/research/history").then(result => { if (active) setItems(result); }).catch(failure => {
      if (!active) return;
      setSignedOut(failure instanceof ApiError && failure.status === 401);
      setError(failure.message);
    });
    return () => { active = false; };
  }, [refresh]);

  const { title, description, emptyMessage, path } = libraryViews[view];
  const embedded = view === "past";
  const Heading = embedded ? "h2" : "h1";
  const collection = items?.filter(item => {
    if (view === "past") return item.status === "completed";
    if (view === "saved") return item.saved;
    return true;
  }) || [];
  const matches = collection.filter(item => item.target_name.toLowerCase().includes(query.trim().toLowerCase()));
  async function remove(id: string) {
    setDeleting(id);
    try {
      await api(`/research/${id}`, "DELETE");
      setItems(previous => previous?.filter(item => item.run_id !== id));
      setError("");
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setDeleting("");
    }
  }

  return <div className={embedded ? "space-y-5" : "desk-page"}>
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div><Heading className={embedded ? "text-xl font-semibold" : "title"}>{title}</Heading>
        <p className="muted mt-2">{description}</p></div>
      <Link className="primary" href="/research">New Research</Link>
    </header>
    {error && <p className="desk-error" role="alert">{error} {signedOut ?
      <Link href={`/sign-in?return=${path}`} className="ml-2 underline">Sign in</Link> :
      <button className="ml-2 underline" onClick={() => setRefresh(value => value + 1)}>Try again</button>}</p>}
    {items ? <>
      <label className="block max-w-md text-sm">Search by topic<input className="field mt-2" type="search" value={query} onChange={e => setQuery(e.target.value)} /></label>
      {matches.length === 0 && <div className="panel muted">{collection.length ? "No research matches your search." : emptyMessage}</div>}
      <div className="space-y-3">{matches.map(item => <div key={item.run_id} className="panel flex flex-wrap items-center justify-between gap-3">
        <div><Link className="font-semibold hover:underline" href={`/${item.status === "completed" ? "reports" : "research"}/${item.run_id}`}>{item.target_name}</Link>
          <p className="muted mt-1 text-sm">{depths[item.depth]} · {new Date(item.created_at).toLocaleDateString()}
            {!embedded && <> · {item.status === "completed" ? "Report ready" : item.status}</>}</p></div>
        {!embedded && ["completed", "failed", "cancelled"].includes(item.status) &&
          <button className="quiet" disabled={!!deleting} onClick={() => { if (window.confirm(`Delete research on ${item.target_name}?`)) void remove(item.run_id); }}>Delete</button>}
      </div>)}</div>
    </> : !error && <div className="panel animate-pulse motion-reduce:animate-none" aria-busy="true">Loading research…</div>}
  </div>;
}
