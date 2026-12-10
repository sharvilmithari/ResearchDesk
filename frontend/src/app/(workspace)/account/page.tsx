"use client";

import { FormEvent, useEffect, useState } from "react";
import { createAuthClient } from "@neon/auth/next";
import Link from "next/link";
import { Account, ApiError, api } from "@/lib/api";

const authClient = createAuthClient();

export default function AccountPage() {
  const [account, setAccount] = useState<Account>();
  const [loading, setLoading] = useState(true);
  const [managed, setManaged] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [profileEmail, setProfileEmail] = useState("");
  const emailChanged = Boolean(account && profileEmail.trim().toLowerCase() !== account.email);

  useEffect(() => {
    api<{ managed: boolean }>("/account/provider").then(({ managed }) => {
      setManaged(managed);
      return api<Account>("/account");
    }).then(value => {
      setAccount(value);
      setProfileEmail(value.email);
    }).catch(failure => {
      if (failure instanceof ApiError && failure.status === 401) {
        window.location.replace("/sign-in?return=/account");
        return;
      }
      setError(failure.message);
    }).finally(() => setLoading(false));
  }, []);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    setPending(true);
    setError("");
    setNotice("");
    try {
      const updated = await api<Account>("/account/profile", "PUT", {
        display_name: values.get("display_name"),
        email: profileEmail,
        current_password: values.get("current_password") || "",
      });
      setAccount(updated);
      setProfileEmail(updated.email);
      const passwordField = form.elements.namedItem("current_password");
      if (passwordField instanceof HTMLInputElement) passwordField.value = "";
      setNotice("Profile saved.");
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setPending(false);
    }
  }

  async function signOut() {
    setPending(true);
    setError("");
    try {
      if (managed) {
        const { error } = await authClient.signOut();
        if (error) throw new Error(error.message || "Sign-out could not be completed.");
      } else {
        await api("/account/session", "DELETE");
      }
      window.location.replace("/");
    } catch (failure) {
      setError((failure as Error).message);
      setPending(false);
    }
  }

  async function deleteAccount(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending || !account) return;
    const values = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    setNotice("");
    try {
      await api("/account", "DELETE", { email: account.email, password: values.get("password") });
      window.location.replace("/");
    } catch (failure) {
      setError((failure as Error).message);
      setPending(false);
    }
  }

  return (
    <section className="panel space-y-5" aria-labelledby="personal-details-heading">
      <h2 id="personal-details-heading" className="text-xl font-semibold">Personal Details</h2>
      {error && <p className="desk-error" role="alert">{error}</p>}
      {notice && <p className="muted text-sm" role="status">{notice}</p>}
      {loading && <p role="status">Loading your account…</p>}
      {account && <>
        <form className="max-w-lg space-y-4" onSubmit={saveProfile}>
          <label className="block text-sm font-medium">Display name
            <input name="display_name" className="field mt-2" autoComplete="nickname" maxLength={80}
              defaultValue={account.preferences.display_name} key={account.preferences.display_name} />
          </label>
          <label className="block text-sm font-medium">Email address
            <input name="email" type="email" className="field mt-2" autoComplete="username" required maxLength={254} readOnly={managed}
              value={profileEmail} onChange={event => setProfileEmail(event.target.value)} />
          </label>
          {emailChanged && <label className="block text-sm font-medium">Current password
            <input name="current_password" type="password" className="field mt-2" autoComplete="current-password" required maxLength={128} />
            <span className="muted mt-2 block text-xs">Confirm your password to update your sign-in email.</span>
          </label>}
          <button className="primary" disabled={pending}>{pending ? "Please wait…" : "Save changes"}</button>
        </form>
        <div className="flex flex-wrap gap-2 border-t border-zinc-500/20 pt-4">
          <Link href="/settings" className="quiet">Preferences</Link>
          <button className="quiet" disabled={pending} onClick={signOut}>Sign out</button>
          {!managed && <button className="quiet" disabled={pending} aria-expanded={deleting} onClick={() => { setDeleting(!deleting); setError(""); setNotice(""); }}>
            {deleting ? "Keep account" : "Delete account"}
          </button>}
        </div>
        {deleting && <form className="space-y-3" onSubmit={deleteAccount}>
          <p className="muted text-sm">Deleting your account permanently removes your profile, research history and saved reports.</p>
          <label className="block text-sm">Confirm password
            <input className="field mt-2" name="password" type="password" autoComplete="current-password" minLength={12} maxLength={128} required />
          </label>
          <button className="primary" disabled={pending}>Permanently delete account</button>
        </form>}
      </>}
    </section>
  );
}
