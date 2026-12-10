"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { createAuthClient } from "@neon/auth/next";
import { Account, ApiError, api, applyTheme } from "@/lib/api";

const authClient = createAuthClient();

export default function AuthForm({ creating, managed, destination }: {
  creating: boolean;
  managed: boolean;
  destination: string;
}) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const action = creating ? "Create account" : "Sign in";
  const otherPage = creating ? "/sign-in" : "/sign-up";
  const otherHref = destination === "/dashboard" ? otherPage : `${otherPage}?return=${encodeURIComponent(destination)}`;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const values = new FormData(event.currentTarget);
    const displayName = String(values.get("display_name") || "").trim();
    const email = String(values.get("email") || "").trim().toLowerCase();
    const password = String(values.get("password") || "");
    if (creating && !displayName) {
      setError("Enter your name.");
      return;
    }
    setPending(true);
    setError("");
    try {
      let account: Account;
      if (managed) {
        const result = creating
          ? await authClient.signUp.email({ email, password, name: displayName })
          : await authClient.signIn.email({ email, password });
        if (result.error) throw new Error(result.error.message || `${action} could not be completed.`);
        account = creating
          ? await api<Account>("/account/profile", "PUT", { email, display_name: displayName })
          : await api<Account>("/account");
      } else if (creating) {
        account = await api<Account>("/account/register", "POST", { email, password, display_name: displayName });
      } else {
        account = await api<Account>("/account/session", "POST", { email, password });
      }
      applyTheme(account.preferences.theme);
      window.location.replace(creating ? "/" : destination);
    } catch (failure) {
      setError(creating && managed && failure instanceof ApiError && failure.status === 401
        ? "Your account was created. If you received a verification email, follow its instructions, then sign in."
        : failure instanceof Error ? failure.message : "Please try again.");
      setPending(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-md px-5 py-12 sm:py-20">
      <section className="glass-panel space-y-6 rounded-3xl p-6 sm:p-8">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">{creating ? "Create your account" : "Sign in"}</h1>
          <p className="muted mt-2 text-sm leading-relaxed">
            {creating ? "Create a workspace to run research and keep your reports." : "Open your research workspace and pick up where you left off."}
          </p>
        </div>
        {error && <p className="desk-error" role="alert">{error}</p>}
        <form className="space-y-4" onSubmit={submit}>
          {creating && (
            <label className="block text-sm font-medium">
              What&apos;s your name?
              <input name="display_name" autoComplete="name" maxLength={80} required className="field mt-2" />
            </label>
          )}
          <label className="block text-sm font-medium">
            Email address
            <input name="email" type="email" autoComplete="username" maxLength={254} required className="field mt-2" />
          </label>
          <label className="block text-sm font-medium">
            Password
            <input name="password" type="password" autoComplete={creating ? "new-password" : "current-password"}
              minLength={creating ? 12 : undefined} maxLength={128} required className="field mt-2"
              aria-describedby={creating ? "password-length" : undefined} />
            {creating && <span id="password-length" className="muted mt-2 block text-xs">Use at least 12 characters.</span>}
          </label>
          <button className="primary flex min-w-full items-center justify-center gap-2" disabled={pending}>
            {pending ? "Please wait…" : action}<ArrowRight size={16} aria-hidden="true" />
          </button>
        </form>
        {creating && <p className="muted text-center text-xs leading-relaxed">
          Read the <Link href="/terms" className="underline">Terms of Use</Link> and <Link href="/privacy" className="underline">Privacy Policy</Link>.
        </p>}
        <p className="muted border-t border-white/10 pt-4 text-center text-sm">
          {creating ? "Already have an account? " : "New to ResearchDesk? "}
          <Link href={otherHref} className="font-medium text-white underline underline-offset-4">
            {creating ? "Sign in" : "Create an account"}
          </Link>
        </p>
      </section>
    </div>
  );
}
