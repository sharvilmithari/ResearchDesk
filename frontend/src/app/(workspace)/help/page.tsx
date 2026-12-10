import Link from "next/link";

export const metadata = { title: "Help & Support" };

export default function HelpPage() {
  return <div className="desk-page"><h1 className="title">Help &amp; Support</h1>
    <section className="panel space-y-4"><h2 className="text-xl font-semibold">Research and reports</h2>
      <details><summary className="cursor-pointer font-medium">How do I start?</summary><p className="muted mt-2">Open New Research, enter a topic, choose an objective and start. The progress page shows when the report is ready.</p></details>
      <details><summary className="cursor-pointer font-medium">Why is part of my report incomplete?</summary><p className="muted mt-2">Some topics have limited public evidence. Review the source notes, then narrow your question or adjust your time range and try again.</p></details>
      <details><summary className="cursor-pointer font-medium">Where do I find a report later?</summary><p className="muted mt-2">Completed reports are in Research History. Save a report to add it to Saved Reports.</p></details>
      <div className="flex flex-wrap items-center gap-3">
        <Link className="primary inline-block" href="/research">New Research</Link>
        <Link className="quiet inline-block" href="/faq">Browse FAQs</Link>
      </div>
    </section>
    <section className="panel space-y-3"><h2 className="text-xl font-semibold">How ResearchDesk uses your data</h2>
      <p className="muted">Your account stores your email, preferences and research history. Research topics and questions may be sent to external search or analysis services to generate reports. Enter topics suitable for public research.</p>
      <p className="muted">You can export your data and delete research sessions from Settings.</p>
      <div className="flex flex-wrap gap-x-4 gap-y-2 text-sm">
        <Link className="underline" href="/settings">Open Settings</Link>
        <Link className="underline" href="/terms">Terms of Use</Link>
        <Link className="underline" href="/privacy">Privacy Policy</Link>
        <Link className="underline" href="/cookies">Cookie Policy</Link>
      </div>
    </section>
  </div>;
}
