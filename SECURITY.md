# Security Model — JARVIS WebGrowth AI

## Controls Implemented
- **Password Hashing:** `bcrypt` (12 salt rounds).
- **Authentication:** Short-lived JWT access tokens + rotating, SHA-256-hashed, revocable refresh tokens.
- **Production Secret Guard:** Server refuses to start when `ENVIRONMENT=production` if `JWT_SECRET_KEY` is weak or default.
- **RBAC & Ownership Isolation:** Every website, job, execution, SEO report, conversation, and notification query is scoped to `owner_id` (unless `admin`). Admin endpoints enforce `require_roles("admin")`.
- **SSRF Prevention:** `validate_safe_url()` allows only `http`/`https`, rejects embedded credentials, blocks `localhost`, metadata hosts, private/loopback/link-local/multicast/reserved IPs both before and after DNS resolution.
- **Browser Automation Guardrails:** Requires `is_verified` or `is_authorized_for_testing`, enforces semaphore concurrency limits, timeouts, max redirects, and explicit `JARVIS-WebGrowth-TestBot/1.0` User-Agent.
- **HTTP Security Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `HSTS` in production.
- **Rate Limiting:** Sliding-window per-client/endpoint rate limiter middleware.
- **Audit Logging:** Authentication events, website changes, role changes, and password updates are recorded in `audit_logs`.

## Dependency Security Update
- Upgraded `next` from `15.2.3` to `15.5.12` (patching **CVE-2025-66478**) and verified with `npm test` and `npm run build`.
