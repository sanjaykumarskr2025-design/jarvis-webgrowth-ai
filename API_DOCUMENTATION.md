# API Documentation — JARVIS WebGrowth AI

Base URL: `/api/v1` (Interactive OpenAPI docs available at `/docs`).

## Authentication
- `POST /auth/register` — Create user (first user receives `admin` role).
- `POST /auth/login` — Authenticate and receive access + refresh JWTs.
- `POST /auth/refresh` — Rotate refresh token and issue new access token.
- `POST /auth/logout` — Revoke refresh token.
- `GET /auth/me` — Current authenticated user profile.
- `POST /auth/forgot-password` — Generate password reset token.
- `POST /auth/reset-password` — Reset password and revoke all active refresh tokens.

## Core Modules
- `GET /dashboard/summary` — Genuine visitor metrics, SEO score, isolated test count, recommendations.
- `GET|POST /websites`, `GET|PATCH|DELETE /websites/{id}` — Website management.
- `POST /websites/{id}/check-status` — Live HTTP health check (SSRF-guarded).
- `POST /websites/{id}/verify/init` & `POST /websites/{id}/verify/{ver_id}/check` — Ownership verification.
- `GET|POST /automation/jobs`, `POST /automation/jobs/{id}/run`, `DELETE /automation/jobs/{id}` — Authorized test jobs.
- `GET /automation/executions`, `POST /automation/executions/{id}/cancel` — Execution history & cancellation.
- `POST /traffic/ingest` — Ingest tracking events via website `tracking_key`.
- `GET /traffic/events`, `GET /traffic/summary` — Classified events with confidence scores & reasons.
- `POST /seo/audit`, `GET /seo/reports` — Live HTML/technical SEO audits.
- `GET /ai/status`, `GET /ai/conversations`, `POST /ai/chat`, `DELETE /ai/conversations/{id}` — AI Growth Assistant.
- `GET /analytics/report`, `GET /analytics/export/csv` — Aggregated analytics and CSV download.
- `GET /notifications`, `POST /notifications/{id}/read`, `POST /notifications/read-all` — Alerts.
- `PATCH /settings/profile`, `POST /settings/change-password` — User settings.
- `GET /admin/users`, `PATCH /admin/users/{id}/role`, `PATCH /admin/users/{id}/status`, `GET /admin/audit-logs` — Admin RBAC & audit logs.
- `WS /ws?token=<access_token>` — Real-time test execution updates.
