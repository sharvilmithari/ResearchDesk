import { redirect } from "next/navigation";
import AppShell from "@/components/AppShell";
import { hasWorkspaceSession } from "@/lib/workspace-session";

export default async function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  if (!(await hasWorkspaceSession())) redirect("/sign-in");
  return <AppShell>{children}</AppShell>;
}
