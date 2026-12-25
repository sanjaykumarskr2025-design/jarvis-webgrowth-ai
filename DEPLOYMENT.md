# Deployment Guide — JARVIS WebGrowth AI

## Environment Requirements
1. Copy `.env.example` to `.env`.
2. Generate a strong secret: `openssl rand -hex 32` and set `JWT_SECRET_KEY`.
3. Set `POSTGRES_PASSWORD`, `CORS_ORIGINS`, `NEXT_PUBLIC_API_URL`, and `NEXT_PUBLIC_WS_URL`.
4. Terminate HTTPS in front of `frontend:3000` and `backend:8000` (e.g., Nginx, Caddy, or cloud load balancer).

## Docker Compose Deployment
```bash
docker compose up --build -d
# Optional local Ollama container:
docker compose --profile ai up -d
```

## Database Migrations
```bash
cd backend
alembic upgrade head
```

## Post-Deploy Smoke Checks
- `GET https://<api-domain>/health` returns `{"status": "ok"}`.
- Register initial admin account via `/register`.
- Add a verified public website and run `/websites/{id}/check-status`.
- Verify `/analytics/report` keeps `is_test_traffic=True` isolated from genuine traffic.

> **Note:** Docker is not installed in the current build environment, so live container deployment and public URL smoke tests have not been executed here.
