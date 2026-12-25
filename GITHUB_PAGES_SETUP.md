# Combining Frontend & Backend with GitHub Pages

> **Important Technical Reality:**  
> **GitHub Pages only serves static files** (HTML, CSS, JavaScript). It **cannot** run Python/FastAPI, PostgreSQL, Redis, WebSockets, or Playwright browser workers directly.
>
> To deploy **JARVIS WebGrowth AI** using GitHub Pages, host:
> 1. **Frontend (Next.js static export)** → **GitHub Pages** (free HTTPS via GitHub Actions).
> 2. **Backend (FastAPI + DB)** → **Render / Railway / Fly.io / VPS** using the included `render.yaml` or `backend/Dockerfile`.

## Step 1: Deploy Backend API (e.g., Render.com)
1. Push this repository to GitHub.
2. Connect the repo in Render (uses [render.yaml](render.yaml)) or Railway (uses `backend/Dockerfile`).
3. Set environment variables on your backend host:
   - `ENVIRONMENT=production`
   - `JWT_SECRET_KEY=<strong random 32+ char secret>`
   - `DATABASE_URL=<your PostgreSQL connection string>`
   - `CORS_ORIGINS=https://<your-github-username>.github.io`
4. Verify your backend health URL returns `{"status":"ok"}`:
   - `https://<your-backend-url>/health`

## Step 2: Configure GitHub Pages Variables
In your GitHub repository: **Settings → Secrets and variables → Actions → Variables**:
- `NEXT_PUBLIC_API_URL` = `https://<your-backend-url>/api/v1`
- `NEXT_PUBLIC_WS_URL` = `wss://<your-backend-url>/ws`

## Step 3: Enable GitHub Pages
1. Go to **Settings → Pages → Build and deployment → Source**.
2. Select **GitHub Actions**.
3. Push to `main` (or trigger **Deploy Frontend to GitHub Pages** manually in the **Actions** tab).
4. Your combined live site will be available at:
   - `https://<your-github-username>.github.io/<repo-name>/`

> *Note:* For Docker-based full-stack self-hosting on a single server, run `docker compose up --build -d` (which uses Next.js `standalone` mode instead of static export).
