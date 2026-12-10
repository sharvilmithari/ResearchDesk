export const metadata = { title: "Your Subscription" };

export default function SubscriptionPage() {
  return (
    <section className="panel space-y-3" aria-labelledby="subscription-heading">
      <div className="flex flex-wrap items-center gap-2">
        <h2 id="subscription-heading" className="text-xl font-semibold">Your Subscription</h2>
        <span className="muted rounded-md border border-zinc-500/25 px-2 py-0.5 text-xs font-medium">Beta</span>
      </div>
      <p className="muted text-sm leading-relaxed">Paid plans and billing are currently unavailable in ResearchDesk.</p>
    </section>
  );
}
