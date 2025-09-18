# Architecture Overview

Components:
- Django web app (primary) runs LangChain-based InsightsAgent
- PGVector-backed vector memory stored in Postgres (extension 'vector')
- Celery worker for background tasks (report generation / scraping)
- Redis as Celery broker & result backend
- React frontend chat UI rendering charts from agent responses
- Optional FastAPI service that exposes a simplified agent endpoint

Data flow for a user query:
1. Frontend sends NL query to Django `/api/query/`
2. Django InsightsAgent retrieves memory from pgvector, inspects DB schema, and crafts SQL via LangChain
3. SQL executed on read-only clone of production analytics DB (configure connection)
4. Results are summarized into JSON insights and stored back into vector memory
5. Frontend renders charts/tables/tasks based on structured insight JSON
