import Link from "next/link";
import {
  ArrowDown, ArrowRight, Building2, ChartNoAxesCombined, ClipboardList,
  FileText, GitCompare, Link2, MessageSquareText, Rocket, Search, Users,
} from "lucide-react";
import { categories } from "@/lib/api";

const workflow = [
  {
    icon: Search,
    title: "Set your research goal",
    detail: "Enter a company, product, website, or topic. Choose an objective and research depth, and add a specific question or region if you need a narrower answer.",
  },
  {
    icon: ClipboardList,
    title: "Follow the research",
    detail: "ResearchDesk searches public sources, filters out unrelated results, and checks where evidence is limited. The progress page shows which stage is active.",
  },
  {
    icon: FileText,
    title: "Review and keep the report",
    detail: "Read the overview, open citations to inspect the evidence, and save or download the report. Completed runs are available in Research History.",
  },
];

const reportSections = [
  { icon: FileText, title: "Overview", detail: "The main findings and why they matter." },
  { icon: ChartNoAxesCombined, title: "Deeper insights", detail: "News, competitors, and feedback when evidence supports them." },
  { icon: Link2, title: "Sources and coverage", detail: "Open citations and see where evidence is limited." },
];

const tools = [
  { focus: "company", icon: Building2, detail: "Understand a company, its products, and recent developments." },
  { focus: "competitors", icon: Users, detail: "Find competitors and see how they position their offerings." },
  { focus: "market", icon: ChartNoAxesCombined, detail: "Track trends and emerging opportunities in an industry." },
  { focus: "customers", icon: MessageSquareText, detail: "Look for recurring themes in public customer feedback." },
  { focus: "comparison", icon: GitCompare, detail: "Compare available features, pricing, and alternatives." },
  { focus: "startup", icon: Rocket, detail: "Explore demand, comparable businesses, and open questions." },
] as const;

export const metadata = { title: "Overview" };

export default function Dashboard() {
  return (
    <div className="desk-page !space-y-10 lg:!space-y-12">
      <section className="glass-panel grid items-center gap-8 rounded-3xl p-6 sm:p-10 lg:grid-cols-[minmax(0,1.15fr)_minmax(16rem,1fr)] xl:p-12">
        <div>
          <p className="muted text-sm font-medium">AI-powered research and market intelligence</p>
          <h1 className="mt-4 max-w-xl text-4xl font-semibold leading-[1.08] tracking-tight sm:text-6xl">Research smarter. Decide better.</h1>
          <p className="muted mt-5 max-w-xl text-base leading-relaxed sm:text-lg">
            Research companies, compare competitors, and understand markets with reports that link findings to public sources.
          </p>
          <div className="mt-7 flex flex-wrap items-center gap-x-5 gap-y-3">
            <Link href="/research" className="primary inline-flex items-center gap-2">New Research <ArrowRight size={17} aria-hidden="true" /></Link>
            <a href="#how-it-works" className="muted inline-flex min-h-10 items-center gap-2 rounded-md text-sm font-medium hover:text-zinc-950 dark:hover:text-white">
              How it works <ArrowDown size={16} aria-hidden="true" />
            </a>
          </div>
        </div>

        <div className="rounded-2xl border border-zinc-500/20 bg-zinc-500/[0.06] p-5 sm:p-6">
          <h2 className="font-semibold">Inside a report</h2>
          <ul className="mt-4 divide-y divide-zinc-500/15">
            {reportSections.map(({ icon: Icon, title, detail }) => (
              <li className="flex items-start gap-3 py-3 first:pt-0 last:pb-0" key={title}>
                <Icon size={18} aria-hidden="true" className="muted mt-0.5 shrink-0" />
                <div>
                  <p className="text-sm font-semibold">{title}</p>
                  <p className="muted mt-1 text-sm leading-relaxed">{detail}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section id="how-it-works" className="scroll-mt-24 space-y-5" aria-labelledby="workflow-title">
        <h2 id="workflow-title" className="title">How it works</h2>
        <ol className="grid gap-4 lg:grid-cols-3">
          {workflow.map(({ icon: Icon, title, detail }) => (
            <li key={title} className="panel">
              <div className="flex size-10 items-center justify-center rounded-xl border border-zinc-500/20 bg-zinc-500/[0.07]">
                <Icon size={20} aria-hidden="true" />
              </div>
              <h3 className="mt-4 text-lg font-semibold leading-snug">{title}</h3>
              <p className="muted mt-2 text-sm leading-relaxed">{detail}</p>
            </li>
          ))}
        </ol>
        <div className="flex flex-wrap gap-x-5 gap-y-3">
          <Link href="/history" className="muted inline-flex items-center gap-2 rounded-md text-sm font-medium hover:underline">
            Research History <ArrowRight size={15} aria-hidden="true" />
          </Link>
          <Link href="/reports" className="muted inline-flex items-center gap-2 rounded-md text-sm font-medium hover:underline">
            Saved Reports <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>
      </section>

      <section className="space-y-5" aria-labelledby="tools-title">
        <h2 id="tools-title" className="title">Explore research tools</h2>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          {tools.map(({ focus, icon: Icon, detail }) => (
            <Link
              key={focus}
              href={`/research?focus=${focus}`}
              className="group flex items-start gap-3 rounded-2xl border border-zinc-500/20 bg-white/60 p-4 transition-colors hover:border-zinc-500/50 dark:bg-zinc-900/60"
            >
              <Icon size={18} className="muted mt-0.5 shrink-0" aria-hidden="true" />
              <div className="min-w-0 flex-1">
                <h3 className="text-sm font-semibold group-hover:underline">{categories[focus]}</h3>
                <p className="muted mt-1 text-sm leading-relaxed">{detail}</p>
              </div>
              <ArrowRight size={16} className="muted mt-0.5 shrink-0" aria-hidden="true" />
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}

