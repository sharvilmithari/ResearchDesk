import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { InformationPage } from "@/components/InformationPage";
import { depths } from "@/lib/api";
import { hasWorkspaceSession } from "@/lib/workspace-session";

export const metadata = {
  title: "How it works",
  description: "Learn how to set up research, follow progress, check sources, and export reports in ResearchDesk.",
};

const steps = [
  {
    title: "Define your research topic",
    content: (
      <>
        <p>Open <strong className="text-zinc-100">New Research</strong> and enter a company name, product, website, or market topic. Use the full company name or official website when the name could refer to several things.</p>
        <p>For example, enter <strong className="text-zinc-100">Apple Inc.</strong> and ask how its iPhone lineup compares with other smartphones under <strong className="text-zinc-100">Specific questions</strong>.</p>
      </>
    ),
  },
  {
    title: "Choose an objective and depth",
    content: (
      <>
        <p>Pick an objective such as Company Research, Competitor Analysis, or Customer Sentiment so ResearchDesk can focus on the information you need. You can also specify a region, time range, and preferred language.</p>
        <dl className="divide-y divide-white/10 rounded-xl border border-white/10 px-4">
          <div className="py-3">
            <dt className="font-semibold text-zinc-100">{depths.quick}</dt>
            <dd className="mt-1">Get a concise overview and the main findings from a smaller search.</dd>
          </div>
          <div className="py-3">
            <dt className="font-semibold text-zinc-100">{depths.standard}</dt>
            <dd className="mt-1">Use a broader search for your chosen objective.</dd>
          </div>
          <div className="py-3">
            <dt className="font-semibold text-zinc-100">{depths.deep}</dt>
            <dd className="mt-1">Explore more queries and sources. A deeper search can take longer.</dd>
          </div>
        </dl>
      </>
    ),
  },
  {
    title: "Follow the research progress",
    content: (
      <>
        <p>Select <strong className="text-zinc-100">Start Research</strong>. ResearchDesk plans searches around your topic, gathers relevant public material, and filters out duplicates and results that do not match the subject.</p>
        <p>The progress page shows the current stage and lets you cancel an active run. When the report is ready, select <strong className="text-zinc-100">Open report</strong>.</p>
      </>
    ),
  },
  {
    title: "Read the findings and check citations",
    content: (
      <>
        <p>Start with the summary, then read the findings relevant to your objective. Where evidence supports it, a report may include competitor comparisons, recent developments, or themes from sampled customer feedback.</p>
        <p>Open citations to read the original sources. Check <strong className="text-zinc-100">Sources and coverage</strong> for limits on what the report could establish.</p>
      </>
    ),
  },
  {
    title: "Revisit, save, or download",
    content: (
      <>
        <p>Find completed reports under <strong className="text-zinc-100">Past Reports</strong> in your account. Select <strong className="text-zinc-100">Save</strong> in a report to add it to Saved Reports for quick access.</p>
        <p>Use <strong className="text-zinc-100">Download</strong> to export a report as a PDF, Markdown, or JSON file.</p>
      </>
    ),
  },
];

export default async function HowItWorksPage() {
  const signedIn = await hasWorkspaceSession();

  return (
    <InformationPage title="How it works" description="Follow a research question from the first search to a report you can check, save, and share.">
      <ol className="space-y-4">
        {steps.map(({ title, content }, index) => (
          <li key={title} className="panel grid grid-cols-[auto_minmax(0,1fr)] items-start gap-x-3 sm:gap-x-4">
            <span aria-hidden="true" className="flex size-8 items-center justify-center rounded-lg border border-white/10 bg-white/5 text-sm font-semibold">
              {index + 1}
            </span>
            <div className="space-y-2">
              <h2 className="min-h-8 text-lg font-semibold leading-8">{title}</h2>
              <div className="muted space-y-3 text-sm leading-relaxed">{content}</div>
            </div>
          </li>
        ))}
      </ol>
      <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
        <Link href={signedIn ? "/research" : "/sign-up"} className="primary inline-flex items-center gap-2">
          {signedIn ? "Start Research" : "Create an account"} <ArrowRight size={16} aria-hidden="true" />
        </Link>
        <Link href="/faq" className="inline-flex min-h-10 items-center rounded-md text-sm text-zinc-300 underline-offset-4 hover:text-white hover:underline">
          Browse FAQs
        </Link>
      </div>
    </InformationPage>
  );
}
