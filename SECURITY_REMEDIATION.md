# Security Remediation Log — JARVIS WebGrowth AI

## SEC-001: SSRF Redirect Bypass — FIXED
- **Files:** `backend/app/core/security.py`, `backend/app/services/website_service.py`, `backend/app/services/seo_service.py`, `backend/app/services/automation_service.py`
- **Fix:** Implemented `safe_http_request()` using `follow_redirects=False` and calling `validate_safe_url(next_url, resolve_dns=True)` on **every** redirect hop up to `AUTOMATION_MAX_REDIRECTS`.
- **Verification:** `test_ssrf_redirect_to_private_ip_blocked` — **PASS**.

## SEC-002: Container Hardening — FIXED (Config)
- **Files:** `frontend/Dockerfile`, `docker-compose.yml`
- **Fix:** Added non-root `nextjs` user (`uid 1001`) in `frontend/Dockerfile`. Bound `postgres` (`5432`) and `redis` (`6379`) host ports to `127.0.0.1` in `docker-compose.yml`.
- **Verification:** Manual inspection complete; container build **NOT RUN** (Docker not installed on this host).

## SEC-003: WebSocket Auth Check — PARTIAL FIX
- **File:** `backend/app/api/routes/ws.py`
- **Fix:** Added database check verifying the JWT subject user exists and `is_active` is `True` before calling `ws_manager.connect()`.
- **Remaining:** Migrate token transport from query string (`?token=...`) to `Sec-WebSocket-Protocol` or first-message auth handshake to avoid proxy query-log exposure.

## SEC-004: Frontend Security Headers & CSP — FIXED (Headers)
- **File:** `frontend/next.config.ts`
- **Fix:** Added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Content-Security-Policy` headers on all routes.
- **Remaining:** Migrate JWT storage from `localStorage` to `HttpOnly; Secure; SameSite=Lax` cookies with CSRF double-submit token for maximum XSS blast-radius reduction.

## SEC-005: Strict Auth Rate Limiting — FIXED
- **File:** `backend/app/core/rate_limit.py`
- **Fix:** Added `STRICT_AUTH_PATHS` capping `/login`, `/register`, `/forgot-password`, and `/reset-password` at `15` requests per window per client IP.
- **Remaining:** Back the limiter with Redis before running multiple API worker replicas.
