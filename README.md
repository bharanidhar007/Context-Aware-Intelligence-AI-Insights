# Manufacturing AI Insights - Complete MVP Package

This expanded repository contains:
- Django backend (primary) with LangChain agent + pgvector readiness
- FastAPI alternative backend (optional) with same endpoints
- Celery background worker + Redis for async report generation and scraping jobs
- Scraper connector example (Playwright placeholder + BeautifulSoup fallback)
- Deployment & operations docs (step-by-step)
- GitHub Actions CI workflow for lint/test/build
- Docker Compose for local dev (Postgres + Redis + Django + Celery + FastAPI + React)

Download and run locally with Docker (recommended). See `docs/DEPLOYMENT.md` for detailed steps.
