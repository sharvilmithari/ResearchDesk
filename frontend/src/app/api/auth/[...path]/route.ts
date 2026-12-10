import { neonAuth } from "@/lib/neon-auth-server";

type Context = { params: Promise<{ path: string[] }> };

async function handle(request: Request, context: Context) {
  const auth = neonAuth();
  if (!auth) return Response.json({ message: "Managed sign-in is unavailable." }, { status: 404 });
  const method = request.method as "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  return auth.handler()[method](request, context);
}

export { handle as GET, handle as POST, handle as PUT, handle as PATCH, handle as DELETE };
