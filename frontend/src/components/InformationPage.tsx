export function InformationPage({ title, description, children }: {
  title: string;
  description: string;
  children: React.ReactNode;
}) {
  return (
    <article className="mx-auto max-w-3xl space-y-7 px-5 py-10 sm:px-8 sm:py-14">
      <header className="space-y-3">
        <h1 className="title">{title}</h1>
        <p className="muted leading-relaxed">{description}</p>
      </header>
      {children}
    </article>
  );
}

export function PolicySection({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-2">
      <h2 className="text-lg font-semibold">{title}</h2>
      <div className="muted space-y-3 text-sm leading-relaxed">{children}</div>
    </section>
  );
}
