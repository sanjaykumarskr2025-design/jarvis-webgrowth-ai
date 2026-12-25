# Changelog

## v1.0.0 — 2026-12-25
- Initial full-stack implementation of **JARVIS WebGrowth AI**:
  - FastAPI backend with 12 route modules, SQLAlchemy 2.0 relational schema, Alembic config, bcrypt/JWT auth, RBAC, rate limiting, security headers, WebSocket updates.
  - Strict SSRF protection and test-traffic isolation (`is_test_traffic=True`).
  - Scikit-learn `IsolationForest` + explainable traffic intelligence engine.
  - Real HTML/HTTP SEO auditing service and isolated browser/HTTP automation worker.
  - Ollama + optional cloud AI adapter + deterministic local metrics analyst.
  - Next.js 15 + React + TypeScript + Tailwind CSS + Recharts responsive dashboard with Royal Blue design system & dark mode.
  - Dockerfiles, `docker-compose.yml`, GitHub Actions CI workflow, and full technical documentation.
- Fixed SSRF direct-IP exception-handling bug caught by automated security tests.
