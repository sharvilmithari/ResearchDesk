import AccountNav from "@/components/AccountNav";

export const metadata = {
  title: { default: "Personal Details", template: "%s | ResearchDesk" },
};

export default function AccountLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="desk-page">
      <h1 className="title">Your account</h1>
      <div className="grid items-start gap-5 md:grid-cols-[14rem_minmax(0,1fr)] md:gap-8">
        <AccountNav />
        <div className="min-w-0">{children}</div>
      </div>
    </div>
  );
}
