import Link from "next/link";
import { ChevronDown } from "lucide-react";
import { InformationPage } from "@/components/InformationPage";

export const metadata = { title: "FAQs" };

const questions = [
  {
    question: "What can I research with ResearchDesk?",
    answer: "Explore companies, competitors, products, industries, market trends, and customer opinions. Start with a specific name or question and add context if the topic could have more than one meaning.",
  },
  {
    question: "How do I start or cancel research?",
    answer: <>Sign in and select <Link href="/research" className="underline">New Research</Link>. Enter a topic, choose an objective and depth, then start. The progress page shows the status and lets you cancel a run that is still active.</>,
  },
  {
    question: "Where does the information in my report come from?",
    answer: "ResearchDesk searches publicly available sources and links supporting material in the report. Coverage varies by topic and source availability. Open the citations to check important claims.",
  },
  {
    question: "Why did I receive a partial report?",
    answer: "Some sources may be unavailable or have limited evidence on your topic. Check the coverage notes and citations in the report. You can try a more specific question or a different time range.",
  },
  {
    question: "Where do I find and download past reports?",
    answer: <>Open <Link href="/account/reports" className="underline">Past Reports</Link> from your account and choose a completed report. The report’s Download menu offers PDF, Markdown, and JSON. Use Save to add a report to Saved Reports.</>,
  },
  {
    question: "How do I manage my account and research data?",
    answer: <>Update your display name in <Link href="/account" className="underline">Personal Details</Link>. In <Link href="/settings" className="underline">Settings</Link>, you can download your workspace data or clear your research history.</>,
  },
  {
    question: "Is there a paid subscription?",
    answer: "Your Subscription is a beta section in your account. Paid plans and billing are currently unavailable.",
  },
];

export default function FaqPage() {
  return (
    <InformationPage title="FAQs" description="Answers about running research, finding reports, and managing your account.">
      <div className="divide-y divide-white/10 overflow-hidden rounded-2xl border border-white/10 bg-white/[0.03]">
        {questions.map(({ question, answer }) => (
          <details key={question} className="group">
            <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 font-medium hover:bg-white/5 focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-indigo-400 [&::-webkit-details-marker]:hidden">
              {question}
              <ChevronDown size={16} aria-hidden="true" className="shrink-0 text-zinc-400 group-open:rotate-180" />
            </summary>
            <p className="muted px-5 pb-5 text-sm leading-relaxed">{answer}</p>
          </details>
        ))}
      </div>
    </InformationPage>
  );
}
