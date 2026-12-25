# Security Test Plan — JARVIS WebGrowth AI

| Test Area | Method | Target |
| :--- | :--- | :--- |
| Security Headers | Automated (`pytest`) | `GET /health` |
| Auth Lifecycle & Token Revocation | Automated (`pytest`) | `/auth/register`, `/login`, `/refresh`, `/logout`, `/reset-password` |
| RBAC Privilege Escalation | Automated (`pytest`) | Non-admin hitting `/admin/users`, `/admin/audit-logs` |
| Cross-Tenant IDOR Isolation | Automated (`pytest`) | Tenant B accessing/modifying/deleting Tenant A websites & jobs |
| Invalid / Wrong-Type / Ghost JWT | Automated (`pytest`) | Refresh token used as access token; non-existent `sub` |
| SQL Injection Resistance | Automated (`pytest`) | SQLi payloads in website name/description fields |
| SSRF Direct & Redirect Blocking | Automated (`pytest`) | Private/loopback/metadata IPs, bad schemes, 302 redirect to `169.254.169.254` |
| Dependency Vulnerabilities | Automated (`npm audit`) | Frontend `package-lock.json` |
| Dynamic Scanning (OWASP ZAP / Trivy) | Manual / CI | **NOT RUN** (tools/Docker unavailable locally) |
| Live Browser E2E XSS/CSRF Checks | Playwright | **NOT RUN** (requires running servers) |
