import { redirect } from "next/navigation";
import AuthForm from "@/components/AuthForm";
import { neonAuth } from "@/lib/neon-auth-server";
import { hasWorkspaceSession, workspaceDestination } from "@/lib/workspace-session";

export type AuthPageProps = {
  searchParams: Promise<{ return?: string | string[] }>;
};

export default async function AuthPage({ searchParams, creating }: AuthPageProps & { creating: boolean }) {
  const destination = workspaceDestination((await searchParams).return);
  if (await hasWorkspaceSession()) redirect(creating ? "/" : destination);
  return <AuthForm creating={creating} managed={Boolean(neonAuth())} destination={destination} />;
}
