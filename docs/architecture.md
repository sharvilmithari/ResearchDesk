# ResearchDesk architecture and operations

Next.js renders the workspace, progress, reports, history and settings. A same-origin proxy forwards product routes to FastAPI. Neon Postgres stores profiles, preferences, job state, reports, provider caches and quota reservations in the `researchdesk` schema. SQLite is available for unlinked local development. One FastAPI worker runs bounded background research.

## Research lifecycle

1. A signed-in user submits a target, objective, depth and optional region, time range and language.
2. FastAPI validates input, checks for a duplicate active request and reserves quota in a SQLite transaction.
3. The worker builds a bounded query plan and optionally uses Gemini to prioritise queries. Credentials stay on the backend.
4. Independent collectors retrieve and deduplicate relevant evidence. The engine caps provider calls, results and execution time and distinguishes failed sources from successful retrieval.
5. The worker checks coverage, optionally runs one follow-up, classifies opinions and produces findings linked to retrieved sources. Potential opportunities are labelled as hypotheses.
6. The worker commits the report and completed job state together. The browser polls recorded stages and counts. Cancellation stops the worker's pending tasks and attempts to abort an active social run.

## Integration status

| Integration | Implementation |
| --- | --- |
| Tavily | Primary credentialed web search using bounded basic queries, publication dates, language and date preferences and cached evidence. |
| Exa | Optional semantic search with Tavily fallback when available. |
| Apify | Optional X opinions using dynamic queries, server-side authorization, item and charge limits, and best-effort cancellation. |
| Gemini | Optional structured query prioritisation, cited competitor extraction, sample sentiment labelling and synthesis. |
| Hacker News, Google News RSS, Wikipedia | Keyless public sources. Some news links use Google News redirects. |

Adapter tests use mocked responses. Live credentialed calls are pending approval and a confirmed budget. Published contracts consulted include the [Apify supplied actor schema](https://apify.com/apidojo/tweet-scraper/input-schema), [Apify run API](https://docs.apify.com/api/v2/actors-runs-post), [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search), and [Exa Search](https://exa.ai/docs/reference/search).

## Migration and controls

ResearchDesk defaults to a new database at `data/researchdesk.db`. An existing database can be opened explicitly and receives an additive schema upgrade. Unowned legacy records stay inaccessible. Back up the database and establish ownership separately before migrating any reports.

The public sample report, integration status, usage, estimate, plan, collection and approval endpoints have been removed. Reusable collection, cache, normalization and analysis patterns from the existing project and the original BTC repository remain in the job pipeline. Direct fetching of user-supplied URLs has been replaced by search against fixed provider destinations.

Account ownership scopes reports, history and preferences. In Neon mode, Auth manages passwords and sessions. The frontend passes short-lived tokens to FastAPI, which verifies issuer and signature before resolving the workspace owner. SQLite development uses locally hashed passwords and revocable sessions. Research requires an account and is protected by origin checks, launch quotas, duplicate detection, concurrency limits, estimated daily budget reservations and an emergency disable setting. Provider-side billing caps are still required because estimates do not reconcile invoices.

## Deployment checklist

- [ ] Deploy one FastAPI worker with scoped Postgres credentials, database backups and restricted log access. Keep the SQLite volume if it contains legacy data.
- [ ] Deploy Next.js over HTTPS. Set its server-only backend URL and the backend’s exact frontend origin. Verify sign-in, polling and downloads through the deployed domain.
- [ ] Configure edge rate limits and trusted proxies for registration and sign-in.
- [ ] Configure provider billing limits. Keep credentialed requests disabled until a smoke test is authorised.
- [ ] During the approved test, run one Quick Research request for a specific company. Enable providers individually and verify evidence, cancellation, error states and actual billed usage.
- [ ] Publish operator-approved terms, privacy policy, retention and support information.
- [ ] Install a Unicode font for any non-Latin PDF languages, or use Markdown or JSON.
- [ ] Before horizontal scaling, move research execution to a durable job queue.

## Release limits

Automated password recovery, email verification, avatars and notification delivery still require implementation. Provider coverage varies. Keyless evidence may be sparse, and language, date and region filtering depend on source support. Review citations before relying on significant findings. The bundled Render blueprint requires a plan that supports a persistent disk.

## Change inventory

| Area | Paths |
| --- | --- |
| Project and deployment | `README.md`, `.env.example`, `.gitignore`, `render.yaml`, `docs/architecture.md` |
| Frontend configuration | `frontend/.env.example`, `next.config.ts`, `package.json`, `package-lock.json` |
| Frontend layout and routes | `frontend/src/app/{layout.tsx,globals.css,icon.svg,page.tsx}`, `account/page.tsx`, `help/page.tsx`, `history/page.tsx`, `reports/page.tsx`, `reports/[id]/page.tsx`, `research/page.tsx`, `research/[id]/page.tsx`, `settings/page.tsx` |
| Frontend shared modules | `frontend/src/components/{AppShell.tsx,ResearchLibrary.tsx}`, `frontend/src/lib/api.ts` |
| FastAPI and database | `backend/app/{__init__.py,main.py}`, `api/{account.py,routes.py}`, `config/settings.py`, `database/db.py`, `schemas/{agent.py,research.py}` |
| Research and exports | `backend/app/services/{job_service.py,research_engine.py,report_export_service.py,cache_service.py,cost_service.py}`, `agents/{planner_agent.py,orchestrator.py,competitor_agent.py,llm_provider.py,report_agent.py,sentiment_agent.py,verifier_agent.py}` |
| Providers and security | `backend/app/tools/{apify_tool.py,tavily_tool.py,exa_tool.py,free_sources_tool.py,query_builder.py}`, `utils/{security.py,logging_config.py}` |
| Tests | `backend/tests/{test_free_sources.py,test_phase1_foundation.py,test_phase2_research_engine.py,test_phase3_agent.py,test_phase5_completion.py}` |
| Removed | `data/demo/sample_report.json`, `backend/app/services/demo_service.py`, `backend/app/schemas/health.py`, `backend/app/utils/rate_limit.py`, `backend/app/agents/opportunity_agent.py`, `docs/phase1_audit_and_architecture.md` |
