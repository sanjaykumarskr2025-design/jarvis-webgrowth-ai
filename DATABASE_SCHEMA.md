# Database Schema — JARVIS WebGrowth AI

Managed with SQLAlchemy 2.0 ORM and Alembic (`backend/alembic/`). Supports PostgreSQL in production and SQLite for local development.

## Tables
| Table | Purpose | Key Constraints / Indexes |
| --- | --- | --- |
| `roles` | RBAC roles (`admin`, `user`, `analyst`) | `name` unique |
| `users` | Accounts, hashed passwords, preferences | `email` unique, FK `role_id` |
| `refresh_tokens` | Hashed refresh tokens for rotation & revocation | `token_hash` unique, FK `user_id` |
| `password_reset_tokens` | Single-use hashed reset tokens | `token_hash` unique, FK `user_id` |
| `websites` | Monitored websites & authorization flags | Unique `(owner_id, domain)`, `tracking_key` unique |
| `website_verifications` | Ownership challenge tokens | `token` unique, FK `website_id` |
| `browser_test_jobs` | Automated test definitions & schedules | FK `website_id` |
| `browser_test_executions` | Individual runs, logs, status, `is_test_traffic` | Index `(job_id, created_at)` |
| `test_results` | Per-check pass/fail/warn records | FK `execution_id` |
| `traffic_events` | Tracked & test traffic events | Index `(website_id, is_test_traffic, created_at)` |
| `traffic_classifications` | Probabilistic labels, confidence, reasons | `traffic_event_id` unique FK |
| `seo_reports` | Live SEO audit snapshots & keywords | FK `website_id` |
| `ai_conversations` | Assistant threads | FK `user_id`, optional `website_id` |
| `ai_messages` | Messages with `provider_used` attribution | FK `conversation_id` |
| `notifications` | User alerts & read status | Index `is_read`, FK `user_id` |
| `audit_logs` | Immutable security & admin audit trail | Index `(action, created_at)` |
