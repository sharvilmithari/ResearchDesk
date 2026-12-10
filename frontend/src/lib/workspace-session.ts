import { cookies } from "next/headers";
import { cache } from "react";
import { backendApiUrl } from "@/lib/backend-url";
import { neonAuth } from "@/lib/neon-auth-server";

export const hasWorkspaceSession = cache(async () => {
  try {
    const auth = neonAuth();
    if (auth) {
      const { data } = await auth.getSession();
      return Boolean(data?.user);
    }

    const session = (await cookies()).get("researchdesk_session");
    if (!session) return false;
    const response = await fetch(backendApiUrl("account"), {
      headers: { cookie: `researchdesk_session=${session.value}` },
      cache: "no-store",
      redirect: "manual",
    });
    return response.ok;
  } catch {
    return false;
  }
});

export function workspaceDestination(value?: string | string[]) {
  if (typeof value !== "string" || !value.startsWith("/") || value.includes("\\") || value.startsWith("//")) {
    return "/dashboard";
  }
  const destination = new URL(value, "http://localhost");
  if (destination.origin !== "http://localhost" || !/^\/(dashboard|research|history|reports|settings|account|help)(\/|$)/.test(destination.pathname)) {
    return "/dashboard";
  }
  return destination.pathname + destination.search + destination.hash;
}
