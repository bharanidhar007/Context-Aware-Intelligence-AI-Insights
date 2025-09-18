# Deployment & Local Dev Guide

## Prerequisites
- Docker & Docker Compose installed
- (Optional) Node.js and npm if running frontend locally without Docker
- A Postgres instance with `vector` extension enabled for pgvector usage (local docker will work)

## Quick local dev (Docker)
1. Copy env files:
   - `cp backend/.env.example backend/.env` and set OPENAI_API_KEY in backend/.env
   - `cp frontend/.env.example frontend/.env` (if needed)
2. Start services:
   ```bash
   docker-compose up --build
   ```
3. Initialize DB & migrations (inside django container):
   ```bash
   docker-compose exec django python manage.py migrate
   docker-compose exec django python manage.py createsuperuser
   ```
4. Enable pgvector extension (connect to Postgres):
   ```bash
   docker-compose exec db psql -U postgres -d manufacturing -c "CREATE EXTENSION IF NOT EXISTS vector;"
   ```
5. Open frontend: http://localhost:3000
   API root: http://localhost:8000/api/

## Production notes
- Use separate Postgres instance for pgvector or managed vector DB (Pinecone/Weaviate) for scale.
- Use a secret manager for OPENAI keys.
- Use a process manager (systemd, Kubernetes) to run celery + web workers.
- Set proper ALLOWED_HOSTS and HTTPS termination at the load balancer.
