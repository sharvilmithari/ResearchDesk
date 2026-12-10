import Link from "next/link";
import { InformationPage, PolicySection } from "@/components/InformationPage";

export const metadata = { title: "Cookie Policy" };

export default function CookiesPage() {
  return (
    <InformationPage title="Cookie Policy" description="What ResearchDesk stores in your browser and how to clear it.">
      <div className="panel space-y-6">
        <PolicySection title="Sign-in cookies">
          <p>Authentication cookies maintain your session and let ResearchDesk verify access to account pages. They expire according to the session settings. You can end your current session by signing out.</p>
        </PolicySection>
        <PolicySection title="Browser storage">
          <p>ResearchDesk uses local storage to remember your workspace appearance. Selecting Got it on the cookie notice also saves its dismissal in that browser.</p>
        </PolicySection>
        <PolicySection title="How to clear site data">
          <p>Clear cookies and site data for ResearchDesk in your browser settings to remove the session and locally stored preferences. The next visit will show the cookie notice again. Blocking session cookies can prevent you from signing in.</p>
          <p>For other account and research data, see the <Link href="/privacy" className="underline">Privacy Policy</Link>.</p>
        </PolicySection>
      </div>
    </InformationPage>
  );
}
