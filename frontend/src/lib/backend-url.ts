export function backendApiUrl(path: string) {
  const base = process.env.RESEARCHDESK_BACKEND_SERVICE_URL
    || process.env.RESEARCHDESK_BACKEND_URL
    || "http://127.0.0.1:8000";
  return new URL(`api/v1/${path}`, base.replace(/\/?$/, "/"));
}
