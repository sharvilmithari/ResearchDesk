import Link from "next/link";
import { ArrowRight, Building2, ChartNoAxesCombined, FileText, Link2, Search, Users } from "lucide-react";
import { hasWorkspaceSession } from "@/lib/workspace-session";

const uses = [
  { icon: Building2, title: "Company research", detail: "Understand what a company sells, how it positions itself, and what has changed recently." },
  { icon: Users, title: "Competitive analysis", detail: "Identify relevant competitors, compare products, and explore recurring themes in customer feedback." },
  { icon: ChartNoAxesCombined, title: "Market research", detail: "Investigate industry trends, look for demand, and identify questions worth testing before building." },
];

const steps = [
  { icon: Search, title: "Ask a research question", detail: "Start with a company, website, product, or topic. Pick your objective and how deeply you want to research it." },
  { icon: Link2, title: "Follow the evidence", detail: "ResearchDesk gathers relevant public sources and organizes the findings. You can follow progress from the workspace." },
  { icon: FileText, title: "Use the report", detail: "Read the findings, open citations, and see where evidence is limited. Save or download the report to revisit it later." },
];

export default async function Home() {
  const signedIn = await hasWorkspaceSession();
  const primaryHref = signedIn ? "/dashboard" : "/sign-up";

  return (
    <div className="mx-auto max-w-6xl space-y-16 px-5 pb-16 pt-10 sm:px-8 sm:pt-16 lg:space-y-20">
      <section className="grid items-center gap-10 py-3 lg:grid-cols-[minmax(0,1.2fr)_minmax(18rem,1fr)] lg:py-10">
        <div>
          <p className="text-sm font-medium text-zinc-400">AI-powered market research</p>
          <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-[1.04] tracking-tight sm:text-6xl xl:text-7xl">
            Research companies and markets with sources you can check.
          </h1>
          <p className="mt-6 max-w-xl text-base leading-relaxed text-zinc-400 sm:text-lg">
            Turn a business question into a cited report. Explore companies, compare competitors, and understand what customers are saying.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-x-5 gap-y-3">
            <Link href={primaryHref} className="primary inline-flex items-center gap-2">
              {signedIn ? "Open workspace" : "Create an account"} <ArrowRight size={17} aria-hidden="true" />
            </Link>
            <Link href="/how-it-works" className="inline-flex min-h-10 items-center gap-2 rounded-md text-sm font-medium text-zinc-300 hover:text-white">
              How it works <ArrowRight size={16} aria-hidden="true" />
            </Link>
          </div>
        </div>

        <div className="glass-panel rounded-3xl p-6 sm:p-8">
          <div className="flex items-center gap-3 border-b border-white/10 pb-5">
            <div className="grid size-10 shrink-0 place-items-center rounded-xl border border-white/10 bg-white/5">
              <FileText size={20} aria-hidden="true" />
            </div>
            <h2 className="text-lg font-semibold">What you get in a report</h2>
          </div>
          <dl className="divide-y divide-white/10">
            <div className="py-4">
              <dt className="font-medium">Main findings</dt>
              <dd className="mt-1 text-sm leading-relaxed text-zinc-400">A summary of what the available evidence tells you about your research question.</dd>
            </div>
            <div className="py-4">
              <dt className="font-medium">Supporting sources</dt>
              <dd className="mt-1 text-sm leading-relaxed text-zinc-400">Clickable citations so you can read the original information.</dd>
            </div>
            <div className="pt-4">
              <dt className="font-medium">Evidence gaps</dt>
              <dd className="mt-1 text-sm leading-relaxed text-zinc-400">Notes on limited coverage to guide your follow-up research.</dd>
            </div>
          </dl>
        </div>
      </section>

      <section aria-labelledby="research-uses" className="space-y-5">
        <h2 id="research-uses" className="title">What you can research</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {uses.map(({ icon: Icon, title, detail }) => (
            <article key={title} className="panel">
              <Icon size={22} aria-hidden="true" className="text-zinc-300" />
              <h3 className="mt-4 text-lg font-semibold">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-zinc-400">{detail}</p>
            </article>
          ))}
        </div>
      </section>

      <section id="how-it-works" aria-labelledby="public-workflow" className="scroll-mt-8 space-y-6 border-t border-white/10 pt-8">
        <h2 id="public-workflow" className="title">From question to report</h2>
        <ol className="grid divide-y divide-white/10 rounded-2xl border border-white/10 bg-white/[0.03] lg:grid-cols-3 lg:divide-x lg:divide-y-0">
          {steps.map(({ icon: Icon, title, detail }) => (
            <li key={title} className="flex items-start gap-4 p-5 sm:p-6 lg:flex-col">
              <div className="grid size-9 shrink-0 place-items-center rounded-lg border border-white/10 bg-white/5">
                <Icon size={18} aria-hidden="true" />
              </div>
              <div className="min-w-0">
                <h3 className="font-semibold">{title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-zinc-400">{detail}</p>
              </div>
            </li>
          ))}
        </ol>
        <div className="flex flex-wrap items-center justify-center gap-3 pt-1 sm:pt-3">
          <Link href={primaryHref} className="primary inline-flex min-h-11 items-center justify-center gap-2">
            {signedIn ? "Open workspace" : "Get started"} <ArrowRight size={16} aria-hidden="true" />
          </Link>
          {!signedIn && <Link href="/sign-in" className="quiet inline-flex min-h-11 items-center justify-center px-4 font-medium">Sign in</Link>}
        </div>
      </section>
    </div>
  );
}
