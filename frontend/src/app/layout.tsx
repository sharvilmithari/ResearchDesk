import type { Metadata } from "next";
import CookieNotice from "@/components/CookieNotice";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "ResearchDesk | Research smarter. Decide better.", template: "%s | ResearchDesk" },
  description: "Your intelligent workspace for company research, competitor analysis, market discovery and customer insights.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="en" suppressHydrationWarning>
    <body className="antialiased">
      {children}
      <CookieNotice />
    </body>
  </html>;
}
