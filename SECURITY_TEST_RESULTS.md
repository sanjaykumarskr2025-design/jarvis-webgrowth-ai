# Security Test Results — JARVIS WebGrowth AI

Date: 2026-12-25

## Executed Automated Tests
Command: `cd backend && python -m pytest -v`
Result: **12 passed in 10.22s (exit code 0)**

| Test Case | Status | Evidence |
| :--- | :---: | :--- |
| `test_health_and_security_headers` | PASS | HTTP 200, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` |
| `test_register_login_refresh_logout` | PASS | Refresh rotation & revocation enforced |
| `test_forgot_and_reset_password` | PASS | Reset token invalidated old password |
| `test_rbac_blocks_regular_user_from_admin` | PASS | HTTP 403 for non-admin |
| `test_ssrf_urls_blocked` | PASS | All 8 bad URL vectors returned HTTP 400 |
| `test_website_crud_and_authorization_guard_for_automation` | PASS | Unauthorized site blocked with HTTP 403 |
| `test_traffic_integrity_separation_and_analytics_csv` | PASS | Test bot isolated from genuine KPIs |
| `test_ai_assistant_local_analyst_and_audit_logs` | PASS | Local analyst reply + audit log written |
| `test_cross_tenant_idor_blocked` | PASS | Tenant B got HTTP 404/403 on Tenant A resources |
| `test_invalid_and_wrong_type_jwt_rejected` | PASS | Garbage, missing, refresh-as-access, and ghost JWTs all returned HTTP 401 |
| `test_sqli_payload_safely_parameterized` | PASS | Payload stored literally; `users`/`websites` tables intact |
| `test_ssrf_redirect_to_private_ip_blocked` | PASS | 302 redirect to `169.254.169.254` raised `SSRFError` |

## Dependency Audit
Command: `cd frontend && npm audit --audit-level=moderate`
Result: **9 vulnerabilities reported (3 moderate, 2 high, 4 critical)** across `next`, `postcss`, `sharp`, `esbuild`, `vite`, `vitest`, `tinypool`. See `VULNERABILITY_REGISTER.md` (SEC-006).

## Tests Not Run in This Environment
- `pip-audit` / `bandit` / `semgrep` / `trivy` / OWASP ZAP: **NOT RUN** (not installed on host).
- Docker container runtime checks & network egress firewall tests: **NOT RUN** (Docker not installed).
