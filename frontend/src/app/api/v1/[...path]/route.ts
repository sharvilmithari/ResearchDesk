import { neonAuth } from "@/lib/neon-auth-server";

type Context = { params: Promise<{ path: string[] }> };

const requestHeaders = ["content-type", "origin", "sec-fetch-site"];
const responseHeaders = ["content-type", "content-disposition", "cache-control", "x-content-type-options"];
const publicPaths = new Set(["health", "account/provider"]);

async function proxy(request: Request, { params }: Context) {
  const { path } = await params;
  if (path.some(part => part === "." || part === "..")) {
    return Response.json({ detail: "Invalid request path." }, { status: 400 });
  }
  const route = path.join("/");
  try {
    const backend = (process.env.RESEARCHDESK_BACKEND_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
    const destination = `${backend}/api/v1/${path.map(encodeURIComponent).join("/")}${new URL(request.url).search}`;
    const headers = new Headers();
    for (const name of requestHeaders) {
      const value = request.headers.get(name);
      if (value) headers.set(name, value);
    }
    if (!publicPaths.has(route)) {
      const auth = neonAuth();
      if (auth) {
        // The SDK exposes this JWT plugin method dynamically.
        if (typeof auth.token === "function") {
          const tokenResult = await auth.token() as { data?: { token?: string } };
          if (tokenResult.data?.token) headers.set("authorization", `Bearer ${tokenResult.data.token}`);
        }
      } else {
        const cookie = request.headers.get("cookie");
        if (cookie) headers.set("cookie", cookie);
      }
    }
    const body = ["GET", "HEAD"].includes(request.method) ? undefined : await request.arrayBuffer();
    const upstream = await fetch(destination, { method: request.method, headers, body, cache: "no-store", redirect: "manual" });
    const output = new Headers({ "cache-control": "no-store" });
    for (const name of responseHeaders) {
      const value = upstream.headers.get(name);
      if (value) output.set(name, value);
    }
    for (const cookie of upstream.headers.getSetCookie()) output.append("set-cookie", cookie);
    return new Response(upstream.body, { status: upstream.status, headers: output });
  } catch {
    return Response.json({ detail: "ResearchDesk is temporarily unavailable." }, { status: 503 });
  }
}

export { proxy as GET, proxy as POST, proxy as PUT, proxy as DELETE };
