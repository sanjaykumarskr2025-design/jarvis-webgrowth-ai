# Deployment Security Checklist — JARVIS WebGrowth AI

- [ ] Set `ENVIRONMENT=production` in `.env` (blocks insecure default `JWT_SECRET_KEY`).
- [ ] Generate `JWT_SECRET_KEY` with `openssl rand -hex 32` (min 32 chars).
- [ ] Set strong `POSTGRES_PASSWORD` and enable Redis password authentication (`requirepass`).
- [ ] Restrict `CORS_ORIGINS` strictly to production HTTPS frontend origins.
- [ ] Terminate TLS/HTTPS in front of both frontend and backend (Nginx / Caddy / Cloud LB).
- [ ] Confirm `postgres:5432` and `redis:6379` are bound to `127.0.0.1` or internal Docker networks only.
- [ ] Enforce container CPU/memory limits and egress firewall rules blocking RFC1918/metadata IPs for browser workers.
- [ ] Resolve `npm audit` critical/high advisories (`next`, `sharp`, `postcss`, `tinypool`/`vitest`) prior to public launch.
- [ ] Migrate JWT storage to `HttpOnly; Secure; SameSite=Lax` cookies + CSRF token for production SaaS multi-tenant launch.
- [ ] Back rate limiting middleware with Redis when scaling beyond 1 API worker.
- [ ] Enable automated backups, restore drills, and log retention policies for PostgreSQL and `audit_logs`.
- [ ] Run `pytest -v`, `pip-audit`, `npm audit`, and OWASP ZAP baseline scan in CI/staging before go-live.
