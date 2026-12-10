# ResearchDesk

**Research smarter. Decide better.**

Your intelligent workspace for company research, competitor analysis, market discovery and customer insights. Research a topic, explore evidence and save or export the report.

## Run locally

Use Python 3.12 or later and Node.js 22.20 or later.

1. For local SQLite, copy `.env.example` to `.env` in a checkout without Neon configuration. For Neon, follow the setup below. Leave `PAID_RESEARCH_ENABLED=false` during local verification.
2. From the repository root, start FastAPI.

   ```powershell
   cd backend
   python -m pip install -r requirements.txt
   python -m uvicorn app.main:app --port 8000
   ```

3. In another terminal, start the frontend.

   ```powershell
   cd frontend
   npm.cmd ci
   npm.cmd run dev
   ```

4. Open [ResearchDesk locally](http://localhost:3000), choose **Get started** or **Sign in**, then select **New Research** from the dashboard. Open the results from the progress page or Research History. Save a completed report to add it to Saved Reports.

With the default configuration, user-initiated research calls public, keyless sources. Set `RESEARCH_ENABLED=false` during UI development to prevent research traffic entirely.

## Neon setup

Link the intended branch with `neon init` and run `neon deploy` from the repository root. Neon writes the Postgres URLs and Auth URLs to an ignored environment file. Add `NEON_AUTH_COOKIE_SECRET` with at least 32 randomly generated characters to that file.

FastAPI uses pooled `DATABASE_URL` for app transactions and `DATABASE_URL_UNPOOLED` to initialize the `researchdesk` schema. The frontend uses managed email/password sign-in through `@neon/auth`. It obtains a branch token server-side for protected API calls. FastAPI verifies the token and binds ownership to the Neon user ID. Supply the same branch's Auth configuration to both deployments.

For a production-style local run, first start FastAPI, then run `npm run build` and `npm start` at the repository root. Set `RESEARCHDESK_BACKEND_URL` in the Next.js environment if the API runs outside its default local address.

SQLite accounts and research history require a separate data migration to appear in Neon. Existing passwords and sessions are not imported. For managed accounts, users can edit the ResearchDesk display name and preferences. Identity email changes and account deletion are handled through Neon administration.

## Vercel Services

Import the repository root into a Vercel project with the Services framework. Next.js handles the website, `/api/auth/*`, and `/api/v1/*`. It reaches the internal FastAPI service through the runtime binding `RESEARCHDESK_BACKEND_SERVICE_URL`, which Vercel provides automatically.

Use Vercel’s environment settings for the Neon Auth and Postgres values below. Set `APP_ENV=production` and set `CORS_ORIGINS` to the exact public frontend origin. Run `vercel dev --local` from the repository root to test both services locally.

## Private configuration

| Setting | Purpose |
| --- | --- |
| `APP_ENV`, `CORS_ORIGINS`, `DATABASE_URL` | Use HTTPS and exact frontend origins in production. Set the pooled Postgres URL or an absolute, persistent SQLite path. |
| `DATABASE_URL_UNPOOLED` | Direct Postgres connection for schema initialization. |
| `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL` | Matched managed identity endpoint and verification keys for this branch. |
| `NEON_AUTH_COOKIE_SECRET` | Server-only Next.js signing secret, at least 32 random characters. |
| `RESEARCHDESK_BACKEND_URL` | Optional server-only backend URL for standalone runs. Vercel Services supplies its own runtime binding. |
| `RESEARCH_ENABLED`, `PAID_RESEARCH_ENABLED` | Global research and credentialed provider controls. |
| `TAVILY_API_KEY` | Primary credentialed web research. |
| `EXA_API_KEY` | Optional semantic search. |
| `APIFY_API_TOKEN`, `APIFY_ACTOR_ID` | Optional public X posts. The supported actor is `apidojo/tweet-scraper`. |
| `LLM_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL` | Optional Gemini planning and synthesis. |
| `DAILY_RESEARCH_LIMIT`, `GLOBAL_DAILY_LIMIT`, `GLOBAL_CONCURRENCY` | Research capacity controls. |
| `DAILY_BUDGET_USD`, `PAID_RUN_RESERVATION_USD`, `APIFY_MAX_CHARGE_USD` | Estimated daily budget and social-run charge cap. |
| `MAX_SEARCH_RESULTS`, `MAX_SOCIAL_POSTS`, `MAX_AGENT_ITERATIONS`, `REQUEST_TIMEOUT_SECONDS`, `JOB_TIMEOUT_SECONDS` | Search, follow-up, social collection and execution bounds. |
| `PDF_FONT_PATH` | Optional Unicode font for PDF export. |

The backend reads provider secrets from its environment. See the shipped environment templates for values and defaults.

## Verify

```powershell
cd backend
python -m pytest -q
```

```powershell
cd frontend
npm.cmd run typecheck
npm.cmd run build
```

Automated provider tests use mocks. See [architecture and operations](docs/architecture.md) for the file inventory, integration status and deployment checklist.
