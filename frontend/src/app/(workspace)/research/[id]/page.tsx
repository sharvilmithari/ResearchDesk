"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import ResearchSnake from "@/components/ResearchSnake";
import { ArrowLeft, ArrowRight, CircleAlert, CircleCheck, LoaderCircle, OctagonX } from "lucide-react";
import { ApiError, api, depths, Job } from "@/lib/api";

const stages: Record<string, string> = {
  queued: "Waiting to start", planning_research: "Understanding your research",
  collecting_news: "Gathering information", discovering_competitors: "Exploring competitors",
  analysing_sentiment: "Analysing public opinions", verifying_evidence: "Evaluating findings",
  generating_report: "Preparing your report", completed: "Report ready",
  failed: "Research interrupted", cancelled: "Research cancelled",
};
const active = (job?: Job) => job && ["queued", "running", "cancelling"].includes(job.status);

export default function Progress() {
  const { id } = useParams<{ id: string }>();
  const [job, setJob] = useState<Job>();
  const [error, setError] = useState<{ message: string; source: "status" | "cancel"; retrying?: boolean }>();
  const [retry, setRetry] = useState(0);
  const [pending, setPending] = useState(false);
  const [now, setNow] = useState(0);

  useEffect(() => {
    let alive = true;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const next = await api<Job>(`/research/${id}/status`);
        if (!alive) return;
        setJob(next);
        setError(undefined);
        if (active(next)) timer = setTimeout(tick, 1300);
      } catch (failure) {
        if (!alive) return;
        const retrying = failure instanceof ApiError && [0, 502, 503, 504].includes(failure.status);
        setError({ message: (failure as Error).message, source: "status", retrying });
        if (retrying) timer = setTimeout(tick, 4000);
      }
    };
    void tick();
    return () => { alive = false; clearTimeout(timer); };
  }, [id, retry]);

  useEffect(() => {
    if (!active(job)) return;
    const timer = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [job?.status]); // Keep elapsed time independent of status polling.

  async function cancel() {
    setPending(true);
    try {
      const next = await api<Job>(`/research/${id}/cancel`, "POST");
      setJob(next);
      setRetry(value => value + 1);
    } catch (failure) {
      setError({ message: (failure as Error).message, source: "cancel" });
    } finally {
      setPending(false);
    }
  }

  const running = active(job);
  const loading = !job && !error;
  const finished = job?.status === "completed";
  const stopped = job?.status === "failed" || job?.status === "cancelled";
  const canPlay = !finished && !stopped && job?.status !== "cancelling" &&
    (loading || error?.retrying || (running && error?.source !== "status"));
  const StatusIcon = loading || running ? LoaderCircle : finished ? CircleCheck : job?.status === "cancelled" ? OctagonX : CircleAlert;
  const statusText = job
    ? job.status === "cancelling" ? "Cancelling research" : stages[job.progress_step] || "Checking status"
    : error ? "Status unavailable" : "Checking status";
  const elapsed = job && Math.max(0, Math.floor(((running ? now : Date.parse(job.updated_at)) - Date.parse(job.created_at)) / 1000));

  return <div className="mx-auto flex w-full max-w-2xl flex-col gap-4 px-5 pb-10 pt-8 sm:px-8 sm:pt-14">
    <Link href="/history" className="muted inline-flex min-h-9 w-fit items-center gap-2 rounded-md text-sm font-medium hover:text-zinc-950 dark:hover:text-white">
      <ArrowLeft size={16} aria-hidden="true" /> Research history
    </Link>

    <section className="glass-panel space-y-5 rounded-2xl p-5 sm:p-7" aria-labelledby="progress-title">
      <header>
        {job && <p className="muted mb-1.5 text-sm">{depths[job.depth]}</p>}
        <h1 id="progress-title" className="break-words text-2xl font-semibold tracking-tight sm:text-3xl">{job?.target_name || "Research progress"}</h1>
      </header>

      <div className="flex min-h-12 items-center gap-3 rounded-xl border border-zinc-500/15 bg-zinc-500/[0.07] px-3.5 py-3 text-sm font-medium" role="status" aria-busy={loading}>
        <StatusIcon size={19} aria-hidden="true" className={loading || running ? "shrink-0 animate-spin motion-reduce:animate-none" : "shrink-0"} />
        <span>{statusText}</span>
      </div>

      {error && <div className="desk-error flex flex-wrap items-center justify-between gap-2" role="alert">
        <span>{error.message}</span>
        <button type="button" onClick={() => setRetry(value => value + 1)} className="font-medium underline">Check again</button>
      </div>}

      {job && <dl className="grid grid-cols-[repeat(auto-fit,minmax(7rem,1fr))] gap-x-4 gap-y-3 border-t border-zinc-500/15 pt-4">
        <div><dt className="muted text-sm">Web sources</dt><dd className="mt-1 text-lg font-semibold tabular-nums">{job.sources_discovered}</dd></div>
        {job.companies_identified > 0 && <div><dt className="muted text-sm">Companies identified</dt><dd className="mt-1 text-lg font-semibold tabular-nums">{job.companies_identified}</dd></div>}
        <div><dt className="muted text-sm">Elapsed time</dt><dd className="mt-1 text-lg font-semibold tabular-nums">{elapsed}s</dd></div>
      </dl>}

      {job?.error_message && <p role="alert" className="desk-error">{job.error_message}</p>}
      {job && (running || finished || stopped) && <div className="flex flex-wrap justify-end gap-2 border-t border-zinc-500/15 pt-4">
        {finished && <Link className="primary inline-flex items-center gap-2" href={`/reports/${id}`}>Open report <ArrowRight size={16} aria-hidden="true" /></Link>}
        {running && <button type="button" className="quiet" disabled={pending || job.status === "cancelling"} onClick={cancel}>Cancel research</button>}
        {stopped && <Link className="primary inline-block" href={`/research?target=${encodeURIComponent(job.target_name)}`}>Set up another run</Link>}
      </div>}
      {canPlay && <ResearchSnake key={id} />}
    </section>
  </div>;
}
