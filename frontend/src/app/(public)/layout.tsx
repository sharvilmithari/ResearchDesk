import Image from "next/image";
import Link from "next/link";
import { hasWorkspaceSession } from "@/lib/workspace-session";

const footerLinks = [
  ["Terms of Use", "/terms"],
  ["FAQs", "/faq"],
  ["Privacy Policy", "/privacy"],
  ["Cookie Policy", "/cookies"],
] as const;

export default async function PublicLayout({ children }: { children: React.ReactNode }) {
  const signedIn = await hasWorkspaceSession();
  return (
    <div className="dark">
      <div className="bw-ambient-bg flex min-h-dvh flex-col text-zinc-50">
        <header className="border-b border-white/10">
          <div className="mx-auto flex min-h-18 max-w-6xl items-center justify-between gap-3 px-4 sm:px-8">
            <Link href="/" aria-label="ResearchDesk home" className="shrink-0 rounded-lg">
              <Image src="/researchdesk-logo.png" alt="ResearchDesk" width={640} height={107}
                sizes="(min-width: 640px) 168px, 128px" className="h-auto w-32 sm:w-42" unoptimized />
            </Link>
            <nav aria-label="Public navigation" className="flex items-center gap-3 sm:gap-6">
              <Link href="/how-it-works" className="hidden rounded-md text-sm text-zinc-300 hover:text-white sm:inline">
                How it works
              </Link>
              {!signedIn && <Link href="/sign-in" className="shrink-0 rounded-md text-sm font-medium">Sign in</Link>}
              <Link href={signedIn ? "/dashboard" : "/sign-up"} className="primary shrink-0">
                {signedIn ? "Open workspace" : "Get started"}
              </Link>
            </nav>
          </div>
        </header>
        <main id="main-content" className="flex-1">{children}</main>
        <footer id="site-footer" className="border-t border-white/15 bg-zinc-950/80">
          <div className="mx-auto flex max-w-6xl flex-col items-center gap-3 px-5 py-6 sm:px-8">
            <Link href="/" aria-label="ResearchDesk home" className="rounded-md">
              <Image src="/researchdesk-logo.png" alt="" width={640} height={107}
                sizes="(min-width: 640px) 144px, 128px" className="h-auto w-32 sm:w-36" unoptimized />
            </Link>
            <nav aria-label="Help and policies">
              <ul className="grid grid-cols-2 gap-x-5 text-center text-sm text-zinc-200 sm:flex sm:flex-wrap sm:justify-center sm:gap-x-6">
                {footerLinks.map(([label, href]) => (
                  <li key={href}>
                    <Link href={href} className="inline-flex min-h-11 items-center rounded-md underline-offset-4 hover:text-white hover:underline">
                      {label}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          </div>
        </footer>
      </div>
    </div>
  );
}
