import Link from "next/link";
import { InformationPage, PolicySection } from "@/components/InformationPage";

export const metadata = { title: "Terms of Use" };

export default function TermsPage() {
  return (
    <InformationPage title="Terms of Use" description="These terms describe how to use ResearchDesk and its research reports.">
      <div className="panel space-y-6">
        <PolicySection title="Your account">
          <p>Use an email address you control and keep your sign-in credentials secure. Sign out when you finish using a shared device.</p>
        </PolicySection>
        <PolicySection title="Acceptable use">
          <p>Use ResearchDesk for lawful research. Submit topics and materials you have the right to use. Keep confidential information, passwords, and unnecessary personal information out of research requests.</p>
          <p>Respect the service’s usage limits and other users’ access. You may only access accounts and reports you have permission to use.</p>
        </PolicySection>
        <PolicySection title="Reports and sources">
          <p>Reports summarize available sources and can contain errors or gaps. Check original sources before relying on important findings. When sharing excerpts or report exports, respect the rights and terms of the source publishers.</p>
        </PolicySection>
        <PolicySection title="Availability and subscriptions">
          <p>Research may be affected by source availability, changing evidence, or usage limits. Paid plans and billing are currently unavailable.</p>
        </PolicySection>
        <PolicySection title="Privacy">
          <p>See the <Link href="/privacy" className="underline">Privacy Policy</Link> for how ResearchDesk handles account and research data.</p>
        </PolicySection>
      </div>
    </InformationPage>
  );
}
