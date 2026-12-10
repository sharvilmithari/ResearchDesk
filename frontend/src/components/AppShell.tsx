"use client";

import { useEffect, useRef } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { ChevronDown, User } from "lucide-react";
import { Account, api, applyTheme, Preferences } from "@/lib/api";

const workspaceLinks = [
  ["Overview", "/dashboard"],
  ["Research", "/research"],
  ["History", "/history"],
  ["Reports", "/reports"],
] as const;

const accountLinks = [
  ["Your account", "/account"],
  ["Settings", "/settings"],
  ["Help & Support", "/help"],
] as const;

function isCurrent(pathname: string, href: string) {
  return pathname === href || pathname.startsWith(href + "/");
}

export default function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const accountMenu = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const updateTheme = () => applyTheme((localStorage.getItem("researchdesk_theme") || "system") as Preferences["theme"]);
    updateTheme();
    media.addEventListener("change", updateTheme);
    api<Account>("/account").then(account => applyTheme(account.preferences.theme)).catch(() => {});
    return () => media.removeEventListener("change", updateTheme);
  }, []);

  useEffect(() => {
    if (accountMenu.current) accountMenu.current.open = false;
    if (isCurrent(pathname, "/account")) return;
    const label = [...workspaceLinks, ...accountLinks].find(([, href]) => isCurrent(pathname, href))?.[0];
    document.title = label ? label + " | ResearchDesk" : "ResearchDesk";
  }, [pathname]);

  return (
    <div className="bw-ambient-bg flex min-h-dvh flex-col">
      <header className="sticky top-0 z-30 border-b border-zinc-500/20 bg-white/95 backdrop-blur-xl dark:bg-zinc-950/95">
        <div className="mx-auto grid max-w-6xl grid-cols-[1fr_auto] items-center gap-x-3 px-5 sm:px-8 md:min-h-16 md:grid-cols-[auto_1fr_auto] lg:px-12">
          <Link href="/dashboard" aria-label="ResearchDesk overview" className="col-start-1 row-start-1 w-fit rounded-md py-3 md:py-0">
            <Image src="/researchdesk-logo.png" alt="ResearchDesk" width={640} height={107}
              className="h-auto w-36 sm:w-40" unoptimized />
          </Link>

          <nav aria-label="Workspace navigation" className="col-span-2 col-start-1 row-start-2 flex min-w-0 items-center gap-1 md:col-span-1 md:col-start-2 md:row-start-1 md:justify-center md:gap-2">
            {workspaceLinks.map(([label, href]) => {
              const current = isCurrent(pathname, href);
              return (
                <Link key={href} href={href} aria-current={current ? "page" : undefined}
                  className={`inline-flex min-h-11 flex-1 items-center justify-center whitespace-nowrap border-b-2 px-2 text-sm font-medium md:min-h-16 md:flex-none md:px-3 ${current
                    ? "border-zinc-900 text-zinc-950 dark:border-zinc-100 dark:text-white"
                    : "muted border-transparent hover:text-zinc-950 dark:hover:text-white"}`}>
                  {label}
                </Link>
              );
            })}
          </nav>

          <details ref={accountMenu} className="relative col-start-2 row-start-1 justify-self-end md:col-start-3"
            onBlur={event => {
              if (!event.currentTarget.contains(event.relatedTarget)) event.currentTarget.open = false;
            }}
            onKeyDown={event => {
              if (event.key === "Escape" && event.currentTarget.open) {
                event.currentTarget.open = false;
                event.currentTarget.querySelector("summary")?.focus();
              }
            }}>
            <summary className="quiet flex min-h-10 cursor-pointer list-none items-center gap-1.5 font-medium [&::-webkit-details-marker]:hidden">
              <User size={15} aria-hidden="true" /> Account <ChevronDown size={13} aria-hidden="true" />
            </summary>
            <div className="absolute right-0 z-10 mt-2 w-44 space-y-0.5 rounded-xl border border-zinc-500/20 bg-white p-1.5 shadow-lg dark:bg-zinc-900">
              {accountLinks.map(([label, href]) => {
                const current = isCurrent(pathname, href);
                return (
                  <Link key={href} href={href} aria-current={current ? "page" : undefined}
                    onClick={() => { if (accountMenu.current) accountMenu.current.open = false; }}
                    className={`block rounded-md px-3 py-2 text-sm hover:bg-zinc-500/10 ${current ? "font-semibold" : "muted"}`}>
                    {label}
                  </Link>
                );
              })}
            </div>
          </details>
        </div>
      </header>

      <main className="min-w-0 flex-1" id="main-content">{children}</main>
    </div>
  );
}

