"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Cookie } from "lucide-react";

const acknowledgmentKey = "researchdesk_cookie_notice_v1";

export default function CookieNotice() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    try {
      setVisible(window.localStorage.getItem(acknowledgmentKey) !== "1");
    } catch {
      setVisible(true);
    }
  }, []);

  function dismiss() {
    setVisible(false);
    try {
      window.localStorage.setItem(acknowledgmentKey, "1");
    } catch {
      // The notice can still be dismissed when browser storage is unavailable.
    }
  }

  if (!visible) return null;

  return (
    <aside aria-labelledby="cookie-notice-title"
      className="fixed inset-x-3 bottom-3 z-40 mx-auto max-w-sm sm:mx-0 rounded-2xl border border-white/15 bg-zinc-950 p-4 text-zinc-50 shadow-xl sm:inset-x-auto sm:right-5 sm:bottom-5">
      <div className="flex items-start gap-3">
        <Cookie size={19} className="mt-0.5 shrink-0 text-zinc-300" aria-hidden="true" />
        <div>
          <h2 id="cookie-notice-title" className="font-semibold">Cookies and browser storage</h2>
          <p className="mt-1 text-sm leading-relaxed text-zinc-300">We use cookies to keep you signed in and browser storage to remember preferences.</p>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 pl-8">
        <Link href="/cookies" className="inline-flex min-h-10 items-center text-sm underline underline-offset-4">Cookie Policy</Link>
        <button type="button" onClick={dismiss} className="min-h-10 rounded-xl bg-zinc-100 px-4 text-sm font-semibold text-zinc-950 hover:bg-white">Got it</button>
      </div>
    </aside>
  );
}
