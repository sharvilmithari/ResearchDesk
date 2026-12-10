import { createNeonAuth } from "@neon/auth/next/server";

let instance: ReturnType<typeof createNeonAuth> | undefined;

export function neonAuth() {
  const baseUrl = process.env.NEON_AUTH_BASE_URL;
  const secret = process.env.NEON_AUTH_COOKIE_SECRET;
  if (!baseUrl) return undefined;
  if (!secret || secret.length < 32) throw new Error("Missing Neon Auth cookie secret.");
  instance ??= createNeonAuth({
    baseUrl,
    cookies: { secret },
    logLevel: "silent",
  });
  return instance;
}
