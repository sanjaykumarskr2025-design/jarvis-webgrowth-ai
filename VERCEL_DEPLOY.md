# Vercel Deployment (FastAPI Backend + Next.js Frontend)

## Deploy Backend to Vercel (Free, No Credit Card)
1. Go to **[vercel.com/new](https://vercel.com/new)** and import **`sanjaykumarskr2025-design/jarvis-webgrowth-ai`**.
2. Set **Root Directory** to **`backend`**.
3. Under **Environment Variables**, add:
   - `ENVIRONMENT` = `production`
   - `JWT_SECRET_KEY` = `<strong random 32+ char secret>`
   - `CORS_ORIGINS` = `https://sanjaykumarskr2025-design.github.io`
   - `DATABASE_URL` = `<your Supabase PostgreSQL Session Pooler URI with %40 for @>`
   - `ALLOW_PUBLIC_REGISTRATION` = `false`
4. Click **Deploy**.
5. Copy your new Vercel URL (e.g., `https://jarvis-webgrowth-api.vercel.app`) and paste it in chat so we can automatically link **GitHub Pages** to it!

> **Note:** On Vercel Serverless, use **Supabase PostgreSQL** for `DATABASE_URL` (local SQLite does not persist across serverless invocations). Playwright Chromium & persistent WebSockets require a container host (like Hugging Face Spaces / Docker). The built-in async HTTP worker handles website checks cleanly on Vercel.
