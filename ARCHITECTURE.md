# Architecture — JARVIS WebGrowth AI

## High-Level System Architecture

```mermaid
flowchart LR
    U[Browser Client] --> FE[Next.js 15 / React / Tailwind / Recharts]
    FE -->|REST + JWT Bearer| API[FastAPI Backend]
    FE <-->|WebSocket /ws| API
    API --> SVC[Service Layer]
    SVC --> REPO[Repository Layer]
    REPO --> DB[(PostgreSQL / SQLite Dev)]
    API --> RD[(Redis Optional)]
    SVC --> WORKER[Isolated Test Worker + SSRF Guard]
    SVC --> SEO[SEO HTML/HTTP Auditor]
    SVC --> ML[Traffic Classifier: IsolationForest + Rules]
    SVC --> AI[AI Adapter: Ollama / Cloud LLM / Local Analyst]
```

## Layered Backend Structure
- `app/api/routes/` — Thin FastAPI routers (validation, dependency injection, HTTP status codes).
- `app/services/` — Business rules, SSRF validation, ML classification, SEO parsing, AI adapters.
- `app/repositories/` — Encapsulated SQLAlchemy query helpers.
- `app/models/entities.py` — Normalized relational schema with foreign keys, unique constraints, and indexes.
- `app/core/` — Centralized env config, bcrypt/JWT/SSRF security utilities, rate limiter, WebSocket manager.

## Traffic Integrity Separation
Every `traffic_events` record carries `is_test_traffic` (boolean, indexed) and `data_source` (`tracker` | `automated_test`).
- Automation workers always tag events `is_test_traffic=True` and link `execution_id`.
- Dashboard KPIs, organic/referral metrics, and conversion totals query exclusively `is_test_traffic=False`.
- Comparison charts plot automated test events as a separate dashed amber series.
