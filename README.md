<div align="center">

# ResearchDesk

### Research smarter. Decide better.

**AI-powered market research and competitive intelligence, in one workspace.**

Research companies, compare competitors, explore industry trends, understand public sentiment, and turn scattered information into structured, source-backed reports.

[**Live Website**](https://YOUR-LIVE-WEBSITE-URL) · [**Demo Video**](https://YOUR-DEMO-VIDEO-URL) · [**Report an Issue**](https://github.com/YOUR-USERNAME/ResearchDesk/issues)

<!-- Replace the three placeholder links above before publishing. -->

</div>

---

## Overview

**ResearchDesk** is an AI-powered market research and competitive intelligence platform built to make research more accessible, efficient, and transparent. It helps entrepreneurs, startups, businesses, students, and independent researchers investigate companies, products, competitors, industries, and business ideas without manually piecing together information from dozens of sources.

Users enter a research topic, choose an objective and research depth, and receive an organized report with relevant findings and supporting references. ResearchDesk brings web research, AI-assisted analysis, customer sentiment, and research management into a single user-friendly workspace.

> **A note on research quality:** AI-generated summaries and interpretations can be incomplete or incorrect. Always review the cited sources before making consequential business or financial decisions.

## The Story Behind ResearchDesk

ResearchDesk began with a technical assessment for an internship: a **Bitcoin sentiment and multi-horizon price prediction project**. That original project explored data collection, X/Twitter sentiment analysis, financial time-series modeling, and dashboard-based reporting.

The internship application was unsuccessful, but the technical foundation was worth developing further.

The idea evolved from **researching one asset (Bitcoin)** to **researching many kinds of businesses, products, and markets**. Reusable concepts—external data ingestion, source processing, sentiment analysis, report generation, and secure API integrations—became the starting point for ResearchDesk.

The result is an independent product with a broader goal: help people discover relevant information, examine competing perspectives, and make better-informed decisions.

## Features

| Capability | What it helps you do |
| --- | --- |
| **Company Research** | Investigate company backgrounds, business activities, positioning, and developments. |
| **Competitor Analysis** | Identify competing businesses and compare their offerings and positioning. |
| **Market Intelligence** | Explore industry changes, trends, and emerging opportunities. |
| **Customer Sentiment** | Examine publicly available opinions, customer concerns, and feedback themes. |
| **Product Comparison** | Compare competing products and their stated features or positioning. |
| **Startup Idea Validation** | Research existing alternatives, possible demand signals, and market gaps. |
| **Sector Performance** | Explore company and sector context where relevant public data is available. |
| **Evidence-Backed Reports** | Review cited findings, source links, and dated information where available. |
| **Research Management** | Save, revisit, and export reports in **PDF** and **Markdown** formats. |
| **Accounts** | Sign in to access your research workspace. |

## How It Works

1. **Sign in** to your ResearchDesk account.
2. **Enter a topic:** a company, product, industry, competitor, or startup idea.
3. **Choose a research objective and depth.**
4. **Add context:** optional questions, region, or other research preferences.
5. **Run research:** ResearchDesk retrieves and analyzes relevant public information using its configured data sources and AI capabilities.
6. **Review the report:** inspect the findings, follow citations, and save or export your research.

### Research Workflow

```mermaid
flowchart TD
    A[Research topic and objectives] --> B[Research planning]
    B --> C[Public information retrieval]
    C --> D[Filtering and source processing]
    D --> E[AI-assisted analysis]
    E --> F[Structured report and citations]
    F --> G[Save, revisit, or export]
```

## Technology Stack

| Layer | Technology |
| --- | --- |
| **Frontend** | Next.js, React, TypeScript |
| **Styling** | Tailwind CSS |
| **Backend** | Python, FastAPI |
| **Database** | Neon PostgreSQL |
| **Authentication** | Neon Auth |
| **AI** | Google Gemini |
| **Research and collection** | Tavily, Exa, Apify |
| **Public information sources** | Wikipedia, Google News, Hacker News |
| **Deployment** | Vercel |
| **Version control** | GitHub |

Third-party services and public information sources are used according to their availability, permissions, and applicable terms. Individual searches may produce different levels of source coverage.

## Screenshots

Add screenshots of your actual deployed application to `docs/screenshots/`, then uncomment or adapt the image links below.

<!--
### Research Workspace
![ResearchDesk research workspace](docs/screenshots/research-workspace.png)

### Intelligence Report
![ResearchDesk intelligence report](docs/screenshots/intelligence-report.png)

### Competitor Analysis
![ResearchDesk competitor analysis](docs/screenshots/competitor-analysis.png)
-->

## Getting Started

> **Maintainer note:** The deployment and exact setup commands depend on this repository's real directory structure. The sections below intentionally avoid guessing file paths or environment variable names. Update this section after checking the codebase.

### Prerequisites

- Node.js and a package manager compatible with the frontend project
- Python and a dependency manager compatible with the FastAPI backend
- A configured Neon PostgreSQL database and Neon Auth project
- Server-side credentials for the external services your deployment enables

### Local Setup

1. Clone this repository:

   ```bash
   git clone https://github.com/YOUR-USERNAME/ResearchDesk.git
   cd ResearchDesk
   ```

2. Install dependencies using the manifests present in the frontend and backend directories.
3. Copy any provided example environment files and configure the required values.
4. Initialize the database using the migration/setup procedure in the repository.
5. Start the FastAPI backend and Next.js frontend using the scripts defined in the project.
6. Open the local frontend address printed by the development server.

**Before publishing:** replace this generalized setup with verified commands (for example, the actual `npm` script, Python environment setup, migrations, and backend start command), plus a sanitized `.env.example`. Do not paste real credentials into the README.

### Environment and Security

ResearchDesk uses server-side integrations for research and AI processing. Keep provider credentials and database connection strings in private environment variables.

- Never commit `.env` files, API keys, database passwords, or session secrets.
- Never use `NEXT_PUBLIC_` for a secret intended only for the backend.
- Protect user data and research history with appropriate authentication and authorization.
- Enforce request limits and budget controls for external API usage.
- Treat scraped and retrieved content as untrusted input.

## Research Transparency

ResearchDesk is designed to make research easier to inspect rather than asking users to trust unsupported conclusions. Reports should preserve source references and distinguish retrieved facts from AI-generated synthesis.

- **Source coverage varies:** not every company or market has equally accessible public information.
- **Sentiment is sample-based:** collected posts and reviews do not represent all customers.
- **Missing information matters:** unavailable financial, pricing, or market data should not be fabricated.
- **Research is not a guarantee:** reports are informational and are not a substitute for independent verification.

## Roadmap

Potential areas for continued improvement:

- [ ] Expand research-source coverage and consistency
- [ ] Improve source quality checks and citation tracing
- [ ] Introduce richer competitor comparison views
- [ ] Strengthen report customization and exports
- [ ] Improve performance, caching, and research cost controls
- [ ] Expand automated testing and monitoring

> These are possible future improvements, not a statement that the current features above have been independently tested in this README.

## Feedback and Contributions

Feedback, bug reports, and suggestions are welcome. Please open a GitHub issue describing the problem or proposed improvement. If contributing code, discuss substantial changes in an issue before opening a pull request.

## License

**License not specified.** Add a `LICENSE` file and update this section if you intend to make the source code available under an open-source license. A public GitHub repository is not automatically open source.

---

<div align="center">

**ResearchDesk** — *Research smarter. Decide better.*

Built from an internship assessment into an independent AI research product.

</div>
