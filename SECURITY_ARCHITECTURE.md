# Security Architecture — JARVIS WebGrowth AI

## 1. System Overview & Trust Boundaries
- **Public Browser Client (Untrusted):** Next.js 15 / React / TypeScript frontend consuming `/api/v1/*` and `/ws`.
- **API Boundary (Trusted Gate):** FastAPI backend enforcing Pydantic v2 validation, sliding-window rate limiting, JWT authentication, RBAC, and tenant ownership checks.
- **Database Boundary:** PostgreSQL 16 (production) / SQLite (local dev) via SQLAlchemy 2.0 ORM with foreign keys enabled and parameterized queries.
- **External Egress Boundary (High Risk):** Isolated automation worker, SEO auditor, and ownership verification making outbound HTTP requests to user-supplied domains. Protected by `validate_safe_url()` and hop-by-hop `safe_http_request()`.
- **AI Boundary:** Optional local Ollama endpoint (`OLLAMA_BASE_URL`) or OpenAI-compatible cloud AI provider; deterministic local metrics analyst fallback requires zero external egress.

## 2. Sensitive Assets
- User accounts and bcrypt-hashed credentials (`users`).
- Hashed refresh tokens & single-use password reset tokens (`refresh_tokens`, `password_reset_tokens`).
- Website ownership challenges and tracking keys (`websites`, `website_verifications`).
- Genuine visitor analytics vs. isolated automated test telemetry (`traffic_events`).
- AI conversations and security audit logs (`ai_conversations`, `audit_logs`).

## 3. Authentication & Data Flows
1. `POST /api/v1/auth/login` verifies bcrypt hash, issues short-lived HS256 JWT access token + rotating SHA-256-hashed refresh token.
2. Protected endpoints verify `Authorization: Bearer <access_token>` and `type == "access"`, then scope every query to `current_user.id` unless `role == "admin"`.
3. `POST /api/v1/auth/refresh` validates the stored unrevoked token, revokes it, and issues a fresh pair.
4. `WS /ws` validates JWT access token **and** verifies the user exists and is active in the database before accepting socket broadcasts.
