# Production Deployment Guide

This application is configured with **zero fake data** by default. On first boot it initializes the database schema and universal RGPV reference metadata (`Semesters 1–8`, standard B.Tech branch codes, and editable grading schemes), then presents a **one-time Administrator Setup screen** at `/login`.

---

## Option 1: Docker Compose (Recommended — PostgreSQL 16 + FastAPI + React/Nginx)

1. Copy `.env.example` to `.env` and set strong values:
   - `POSTGRES_PASSWORD` (strong random password)
   - `JWT_SECRET_KEY` (generate with `openssl rand -hex 32`)
   - `SEED_SYNTHETIC_DATA=false`
2. Build and launch:
   ```bash
   docker compose up -d --build
   ```
3. Visit `http://localhost:3000` (or your domain behind HTTPS / Caddy / Nginx).
4. Complete the one-time **Create Administrator Account** wizard to register your college, academic year, and admin login. The setup endpoint locks permanently (`HTTP 403`) once created.

---

## Option 2: Cloud Hosting (Render / Railway / Fly.io + Vercel)

### Backend + PostgreSQL (Render or Railway)
- Provision a **PostgreSQL** database.
- Deploy `backend/` using `backend/Dockerfile` or start command:
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```
- Set environment variables:
  - `DATABASE_URL=<postgres-connection-url>`
  - `JWT_SECRET_KEY=<64-char-random-secret>`
  - `CORS_ORIGINS=https://your-frontend-domain.com`
  - `SEED_SYNTHETIC_DATA=false`

### Frontend (Vercel / Netlify / Cloudflare Pages)
- Root directory: `frontend/`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_BASE_URL=https://your-backend-domain.com/api`

---

## Security Checklist Before Going Live
- Use HTTPS everywhere.
- Generate a unique `JWT_SECRET_KEY` (`openssl rand -hex 32`).
- Complete the first-run **Admin Setup** immediately after deployment.
- Restrict `CORS_ORIGINS` strictly to your deployed frontend domain.
- Regularly back up your PostgreSQL database.
