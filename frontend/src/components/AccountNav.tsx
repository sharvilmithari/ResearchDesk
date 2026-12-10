"use client";

import Link from "next/link";
import { useSelectedLayoutSegment } from "next/navigation";
import { CreditCard, Files, UserRound } from "lucide-react";

const sections = [
  { segment: null, href: "/account", label: "Personal Details", icon: UserRound },
  { segment: "subscription", href: "/account/subscription", label: "Your Subscription", icon: CreditCard },
  { segment: "reports", href: "/account/reports", label: "Past Reports", icon: Files },
];

export default function AccountNav() {
  const selected = useSelectedLayoutSegment();

  return (
    <nav aria-label="Account sections" className="rounded-2xl border border-zinc-500/20 bg-white/70 p-2 dark:bg-zinc-900/60">
      <ul className="space-y-1">
        {sections.map(({ segment, href, label, icon: Icon }) => {
          const current = selected === segment;
          return (
            <li key={href}>
              <Link href={href} aria-current={current ? "page" : undefined}
                className={`flex min-h-11 flex-wrap items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium ${current
                  ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-950"
                  : "hover:bg-zinc-500/10"}`}>
                <Icon size={16} aria-hidden="true" className="shrink-0" />
                {label}{segment === "subscription" && <span className="rounded-md border border-current/25 px-1.5 text-[11px]">Beta</span>}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
