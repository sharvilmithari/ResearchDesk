import Link from "next/link";
import { InformationPage, PolicySection } from "@/components/InformationPage";

export const metadata = { title: "Privacy Policy" };

export default function PrivacyPage() {
  return (
    <InformationPage title="Privacy Policy" description="How ResearchDesk handles the information you provide and the research you run.">
      <div className="panel space-y-6">
        <PolicySection title="Account and workspace data">
          <p>ResearchDesk stores your email address, display name, preferences, research requests, history, and reports. Sign-in and session records help secure access to your workspace. ResearchDesk uses Neon for managed sign-in and database storage in its cloud setup.</p>
        </PolicySection>
        <PolicySection title="How your information is used">
          <p>We use account information to sign you in and apply your preferences. We use research inputs to retrieve relevant sources, generate reports, and let you revisit or download your work. Operational records help protect accounts, apply usage limits, and diagnose errors.</p>
        </PolicySection>
        <PolicySection title="External services and sources">
          <p>Depending on the request and enabled features, search queries or source excerpts may be processed by external search, social data, or AI services. These can include Google News, Wikipedia, Hacker News search, Tavily, Exa, Apify, and Gemini. Enter only information suitable for public research.</p>
          <p>When you follow a source link, the destination handles your visit under its own privacy policy.</p>
        </PolicySection>
        <PolicySection title="Your data controls">
          <p>Update your display name in <Link href="/account" className="underline">Personal Details</Link>. You can download your workspace data or clear your research history in <Link href="/settings" className="underline">Settings</Link>.</p>
        </PolicySection>
        <PolicySection title="Cookies and browser storage">
          <p>See the <Link href="/cookies" className="underline">Cookie Policy</Link> for how your browser remembers your sign-in and preferences.</p>
        </PolicySection>
      </div>
    </InformationPage>
  );
}
