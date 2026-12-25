# JARVIS WebGrowth AI

Production-oriented SaaS platform combining **authorized browser testing & automation** with **genuine website traffic growth intelligence**, live SEO auditing, and AI-powered recommendations.

> **Traffic Integrity Guarantee:** Automated test traffic is strictly flagged (`is_test_traffic=True`, `User-Agent: JARVIS-WebGrowth-TestBot/1.0`) and isolated from genuine visitor analytics. Zero fake impressions, zero fake clicks, zero CAPTCHA bypass, and zero anti-bot evasion.

## Modules Implemented
1. **Authentication & RBAC** (`/login`, `/register`, `/forgot-password`) — bcrypt hashing, JWT access + rotating refresh tokens, password reset, first-user admin bootstrap.
2. **Overview Dashboard** (`/dashboard`) — genuine visitor totals, organic/referral breakdown, conversions, SEO scores, isolated test-traffic comparison chart, growth recommendations.
3. **Website Management** (`/websites`) — CRUD, ownership verification (`meta_tag`, `well_known_file`), live HTTP status checks, explicit test authorization guard.
4. **Browser Automation** (`/automation`) — isolated test sessions (Playwright-ready with async HTTP worker fallback), SSRF guard, navigation/link/form/viewport/perf scenarios, execution logs, cancellation.
5. **Traffic Intelligence** (`/traffic`) — scikit-learn `IsolationForest` anomaly detection + explainable hybrid classifier with confidence scores, quality scores, and reasons.
6. **SEO Intelligence** (`/seo`) — live HTML parsing for `<title>`, meta description, headings, alt tags, broken link checks, `robots.txt`, `sitemap.xml`, latency, and extracted keywords.
7. **AI Growth Assistant** (`/ai-assistant`) — Ollama local LLM client + optional OpenAI-compatible cloud AI adapter + honest local metrics analyst.
8. **Analytics & Reports** (`/analytics`) — daily trends, traffic sources, devices, countries (reported as `Unknown` when unavailable), top landing pages, CSV export.
9. **Notifications** (`/notifications`) — downtime, failed tests, SEO issues, traffic spikes, job completion alerts + WebSocket real-time push.
10. **Settings & Admin** (`/settings`, `/admin`) — profile, notification preferences, password change, user role management, security audit logs.

## Quick Start (Local Development)

### Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```
App URL: `http://localhost:3000`

### Full Stack with Docker Compose (PostgreSQL + Redis + Optional Ollama)
```bash
cp .env.example .env
# Edit .env and set strong JWT_SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build -d
# Optional local Ollama profile:
docker compose --profile ai up -d
```

## Running Tests
```bash
# Backend
cd backend && pytest -v

# Frontend
cd frontend && npm test && npm run build
```
