import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { parseEnv } from "node:util";
import type { NextConfig } from "next";

const root = resolve(process.cwd(), "..");
for (const path of [resolve(root, ".env.local"), resolve(root, ".env")]) {
  if (!existsSync(path)) continue;
  const settings = parseEnv(readFileSync(path, "utf8"));
  for (const key of ["NEON_AUTH_BASE_URL", "NEON_AUTH_COOKIE_SECRET", "RESEARCHDESK_BACKEND_URL"]) {
    if (!process.env[key] && settings[key]) process.env[key] = settings[key];
  }
}

const nextConfig: NextConfig = {
  reactStrictMode: true,
  turbopack: { root: process.cwd() },
};

export default nextConfig;
