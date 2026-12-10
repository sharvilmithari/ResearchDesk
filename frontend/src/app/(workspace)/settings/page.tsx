"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { Account, api, applyTheme, Depth, depths, Format, Language, languages, Preferences } from "@/lib/api";

export default function SettingsPage() {
  const [account, setAccount] = useState<Account>();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);
  useEffect(() => {
    api<Account>("/account").then(setAccount).catch(failure => setError(failure.message));
  }, []);

  function update<K extends keyof Preferences>(key: K, value: Preferences[K]) {
    setAccount(current => current && { ...current, preferences: { ...current.preferences, [key]: value } });
    if (key === "theme") applyTheme(value as Preferences["theme"]);
  }
  async function save(event: FormEvent) {
    event.preventDefault();
    if (!account) return;
    setPending(true);
    setError("");
    setNotice("");
    try {
      const updated = await api<Account>("/account/preferences", "PUT", account.preferences);
      setAccount(updated);
      applyTheme(updated.preferences.theme);
      setNotice("Preferences saved.");
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setPending(false);
    }
  }
  async function clearHistory() {
    if (!window.confirm("Permanently delete all research sessions and saved reports?")) return;
    setPending(true);
    setError("");
    setNotice("");
    try {
      await api("/research/history", "DELETE");
      setNotice("Research history cleared.");
    } catch (failure) {
      setError((failure as Error).message);
    } finally {
      setPending(false);
    }
  }
  const prefs = account?.preferences;
  return <div className="desk-page">
    <h1 className="title">Settings</h1>
    {error && <p className="desk-error" role="alert">{error} {!account && <Link className="underline" href="/sign-in?return=/settings">Sign in</Link>}</p>}
    {notice && <p className="panel" role="status">{notice}</p>}
    {account && <Link className="quiet inline-block" href="/account">Edit account information</Link>}
    {prefs && <form className="space-y-4" onSubmit={save}>
      <section className="panel space-y-4">
        <h2 className="text-xl font-semibold">Appearance</h2>
        <label className="block text-sm">Theme<select className="field mt-2" value={prefs.theme} onChange={e => update("theme", e.target.value as Preferences["theme"])}>
          <option value="system">Follow system</option><option value="light">Light</option><option value="dark">Dark</option>
        </select></label>
      </section>
      <section className="panel space-y-4">
        <h2 className="text-xl font-semibold">Research preferences</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm">Default depth<select className="field mt-2" value={prefs.depth} onChange={e => update("depth", e.target.value as Depth)}>
            {Object.entries(depths).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select></label>
          <label className="text-sm">Preferred region<input className="field mt-2" maxLength={80} value={prefs.region} onChange={e => update("region", e.target.value)} /></label>
          <label className="text-sm">Research language<select className="field mt-2" value={prefs.language} onChange={e => update("language", e.target.value as Language)}>
            {Object.entries(languages).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select></label>
          <label className="text-sm">Default export format<select className="field mt-2" value={prefs.report_format} onChange={e => update("report_format", e.target.value as Format)}>
            <option value="pdf">PDF</option><option value="markdown">Markdown</option><option value="json">JSON</option>
          </select></label>
        </div>
      </section>
      <button className="primary" disabled={pending}>Save preferences</button>
    </form>}
    {account && <section className="panel space-y-3">
      <h2 className="text-xl font-semibold">Privacy and data</h2>
      <div className="flex flex-wrap gap-2"><Link className="quiet" href="/history">Manage research history</Link>
        <a className="quiet" href="/api/v1/research/data">Download my data</a>
        <button className="quiet" disabled={pending} onClick={clearHistory}>Clear research history</button>
      </div>
    </section>}
    <section className="panel space-y-2"><h2 className="text-xl font-semibold">About ResearchDesk</h2>
      <p className="muted">Your workspace for company research, competitor analysis, market discovery and customer insights.</p>
      <Link className="underline" href="/help">Help and data information</Link>
    </section>
  </div>;
}
