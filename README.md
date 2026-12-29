<div align="center">

# AfterBuy

**Post-Purchase Ownership, Warranty, & Refund Reconciliation Platform**  
*You buy the product. AfterBuy tracks everything that comes after.*

![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18.3-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy_2.0-Async-D71F00?style=for-the-badge)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-1C3C3C?style=for-the-badge)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)

**[Live App](https://afterbuy-alpha.vercel.app/)** •
[Overview](#overview) •
[Features](#key-features) •
[Architecture](#architecture--project-structure) •
[Quick Start](#quick-start) •
[Environment Config](#environment-configuration) •
[API Reference](#api-reference) •
[Troubleshooting](#troubleshooting)

</div>

---

## Overview

**AfterBuy** is a full-stack post-purchase management platform built with **FastAPI (Python 3.12)**, **PostgreSQL**, **Redis**, and **React + TypeScript**. It consolidates scattered invoices, return windows, warranties, refund tracking, appliance maintenance, product recalls, and support preparation into one workspace.

AfterBuy strictly separates deterministic engineering from optional language-model assistance:
- **Deterministic Core:** Financial reconciliation, return-deadline math, policy evaluation, state transitions, and reminder scheduling run with deterministic Python services and PostgreSQL constraints.
- **LangGraph Support Workflow:** Claim preparation runs as a compiled **LangGraph `StateGraph`** (`build_checklist` -> conditional routing to `llm_draft` or `deterministic_draft` fallback). When enabled by the user in Settings, it redacts emails and phone/account numbers before calling an external model, and falls back automatically to a structured template on timeout or when no provider key is set.

---

## Key Features

- **Authentication & Privacy Controls:** Argon2id password hashing, short-lived JWT access tokens, rotating refresh tokens with reuse detection, Google OAuth, 6-digit email OTP password reset (Resend HTTPS API / SMTP), JSON data export, and account deletion.
- **Document Center & OCR:** Drag-and-drop upload for PDFs, images (`.png`, `.jpg`, `.webp`), and text invoices with SHA-256 duplicate detection, PyMuPDF text extraction, Tesseract OCR fallback for scanned/image PDFs, and manual field review.
- **Purchase Library & Timeline:** Search, category and custom-type filtering, ownership status tracking (`ACTIVE`, `RETURNED`, `SOLD`, `DONATED`, `RETIRED`, `ARCHIVED`), linked invoice downloads, and chronological ownership timelines.
- **Warranties & Return Policies:** Editable merchant return policy rules, deterministic return eligibility evaluation (marks `unknown` rather than fabricating missing policies), and warranty tracking with 30-day prior expiration reminders.
- **Refund Reconciliation:** Bank CSV statement import with duplicate-row skipping, exact reference matching, configurable weighted similarity scoring (`0.40` amount, `0.25` reference, `0.20` merchant, `0.15` date), and one-to-one maximum-weight bipartite matching via SciPy (`linear_sum_assignment`), with manual confirmation for lower-confidence matches.
- **Maintenance & Recall Monitoring:** Recurring service schedules with 3-day prior reminders, service cost records, an annualized Repair vs. Replacement cost calculator, and exact brand/model recall matching.
- **Support Assistant (LangGraph):** Orchestrates a stateful `StateGraph` pipeline that builds claim checklists, attaches order/invoice/warranty evidence references, drafts messages (via PII-redacted LLM or deterministic template fallback), and requires explicit user approval.

---

## Architecture & Project Structure

```text
React + TypeScript (Vite, Tailwind, TanStack Query)
        │
        ▼  REST (/api/v1) + WebSocket (/api/v1/ws/events)
FastAPI Modular Monolith
  ├── Deterministic Engines (Policy Eligibility, Bipartite Refund Matcher, Calculator)
  ├── Agent Workflow (LangGraph StateGraph: Checklist, PII-Redacted LLM, Fallback)
  ├── Ingestion & OCR (PyMuPDF + Tesseract OCR + SHA-256 Dedupe)
  ├── Transactional Outbox + Redis Streams / Sorted Sets / PubSub
  └── PostgreSQL (SQLAlchemy 2.x Async + Alembic) + S3 / Local Storage
```

```text
AFTERBUY/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph StateGraph workflow, PII redaction, run tracing
│   │   ├── analytics/       # Ownership and category spend overview
│   │   ├── auth/            # JWT, refresh rotation, Google OAuth, OTP reset
│   │   ├── config/          # Environment settings (Pydantic Settings)
│   │   ├── core/            # Async SQLAlchemy, Redis client, security, logging
│   │   ├── documents/       # Upload, SHA-256 dedupe, PyMuPDF + Tesseract OCR
│   │   ├── events/          # Transactional outbox & Redis Streams publisher
│   │   ├── maintenance/     # Service schedules, records, repair-vs-replace calc
│   │   ├── notifications/   # Durable reminders, Redis Sorted Sets, WebSocket
│   │   ├── policies/        # Verified return policies, warranties, eligibility
│   │   ├── purchases/       # Orders, purchase items, ownership timeline
│   │   ├── recalls/         # Brand/model recall matching
│   │   ├── refunds/         # CSV import & weighted bipartite reconciliation
│   │   ├── users/           # Profile, preferences, data export, deletion
│   │   └── workers/         # Redis Streams & reminder scheduler worker
│   ├── migrations/          # Alembic migrations (0001 to 0004)
│   ├── tests/               # Unit and integration tests (Pytest + HTTPX)
│   ├── Dockerfile           # Local dev container
│   └── Dockerfile.prod      # Production Uvicorn container (with Tesseract OCR)
├── frontend/
│   ├── src/                 # React + TypeScript SPA
│   ├── nginx.conf           # Production SPA routing
│   └── vercel.json          # Vercel SPA rewrite rules
├── docker-compose.yml       # Local development stack
└── docker-compose.prod.yml  # Production stack (Nginx + Uvicorn + Worker)
```

---

## Quick Start

### Option A: Docker Compose (Recommended)

1. **Clone the repository and create `.env`:**
   ```bash
   git clone https://github.com/Santhosh-0511/AFTERBUY.git
   cd AFTERBUY
   cp .env.example .env
   ```
   Generate a `SECRET_KEY` with `openssl rand -hex 32` and paste it into `.env`.

2. **Start PostgreSQL, Redis, Backend, and Frontend:**
   ```bash
   docker compose up -d --build
   docker compose exec backend alembic upgrade head
   ```

3. **Open the app:**
   - **Web App:** `http://localhost:5173`
   - **Swagger API Docs:** `http://localhost:8000/api/docs`

### Option B: Local Without Docker (SQLite + Vite)

1. **Backend (Terminal 1):**
   ```bash
   cd backend
   python3 -m venv .venv
   .venv/bin/pip install -e ".[dev]"
   export DATABASE_URL="sqlite+aiosqlite:///./afterbuy.db"
   export SECRET_KEY="$(openssl rand -hex 32)"
   .venv/bin/alembic upgrade head
   .venv/bin/uvicorn app.main:app --reload --port 8000
   ```

2. **Frontend (Terminal 2):**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

### Running Tests & Linting

```bash
cd backend && .venv/bin/ruff check app tests && .venv/bin/pytest -v
cd frontend && npm run build
```

---

## Environment Configuration

Copy `.env.example` to `.env` (for backend) or configure in your hosting dashboard:

| Variable | Required | Description |
| :--- | :--- | :--- |
| `SECRET_KEY` | Yes | 64-char hex secret for signing JWTs (`openssl rand -hex 32`) |
| `DATABASE_URL` | Yes | Async SQLAlchemy URL (`postgresql+asyncpg://...` or `sqlite+aiosqlite://...`) |
| `REDIS_URL` | Local / Prod | Redis URL (`redis://localhost:6379/0`) |
| `CORS_ORIGINS` | Yes | Comma-separated allowed frontend origins |
| `VITE_API_BASE_URL` | Yes (Frontend) | Backend API base URL (`http://localhost:8000/api/v1`) |
| `GOOGLE_CLIENT_ID` / `SECRET` / `REDIRECT_URI` | Optional | Enables **Continue with Google** OAuth |
| `SMTP_HOST` / `PORT` / `USER` / `PASSWORD` / `FROM_EMAIL` | Optional | Enables 6-digit email OTP password reset (supports Resend HTTPS API when `SMTP_HOST=smtp.resend.com` or key starts with `re_`) |
| `S3_ENDPOINT_URL` / `ACCESS_KEY` / `SECRET_KEY` / `BUCKET_NAME` | Optional | S3-compatible object storage (falls back to local disk if unset) |
| `OPENAI_API_KEY` / `LLM_MODEL` | Optional | Enables optional support draft polishing when consented |

---

## API Reference

All endpoints are versioned under `/api/v1`:

| Module | Endpoints |
| :--- | :--- |
| **Auth** | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `GET /auth/google/login`, `POST /auth/google/callback`, `POST /auth/forgot-password`, `POST /auth/reset-password` |
| **Users** | `PATCH /users/me`, `PATCH /users/me/preferences`, `GET /users/me/export`, `DELETE /users/me` |
| **Purchases** | `GET /purchases`, `POST /purchases`, `GET /purchases/{id}`, `PATCH /purchases/{id}`, `DELETE /purchases/{id}`, `GET /purchases/{id}/timeline`, `GET /purchases/{id}/documents` |
| **Documents** | `GET /documents`, `POST /documents/upload`, `GET /documents/{id}`, `POST /documents/{id}/confirm-extraction`, `GET /documents/{id}/download`, `DELETE /documents/{id}` |
| **Policies & Warranties** | `GET /policies`, `POST /policies`, `PATCH /policies/{id}`, `DELETE /policies/{id}`, `GET /purchases/{id}/return-eligibility`, `GET /warranties`, `POST /warranties`, `GET /returns`, `POST /returns`, `PATCH /returns/{id}` |
| **Refunds & CSV** | `GET /refunds`, `POST /refunds`, `POST /refunds/reconcile`, `GET /refunds/{id}/matches`, `POST /refunds/{id}/confirm-match`, `POST /transactions/import`, `GET /transactions` |
| **Maintenance & Recalls** | `GET /maintenance/schedules`, `POST /maintenance/schedules`, `GET /maintenance/records`, `POST /maintenance/records`, `POST /maintenance/repair-vs-replace`, `GET /recalls`, `POST /recalls/check`, `PATCH /recalls/{id}` |
| **Support & Notifications** | `GET /support/cases`, `POST /agents/prepare-support-request`, `PATCH /support/cases/{id}`, `GET /notifications`, `PATCH /notifications/{id}/read`, `DELETE /notifications/{id}`, `WS /api/v1/ws/events` |
| **Analytics & Health** | `GET /analytics/overview`, `GET /api/v1/health` |

---

## Troubleshooting

1. **Database tables missing (`relation "users" does not exist`)**
   - **Cause:** Alembic migrations have not been applied to PostgreSQL/SQLite.
   - **Fix:** Run migrations from `backend/`:
     ```bash
     alembic upgrade head
     ```

2. **Neon + `asyncpg` SSL or parameter errors**
   - **Cause:** `asyncpg` does not accept `sslmode=require` or `channel_binding=require`.
   - **Fix:** Use `postgresql+asyncpg://...` and `?ssl=require` in `DATABASE_URL`.

3. **Frontend API calls return CORS or network errors**
   - **Cause:** `CORS_ORIGINS` on the backend does not include the exact frontend origin (e.g., `http://localhost:5173` or `https://afterbuy-alpha.vercel.app` without a trailing slash).
   - **Fix:** Set `CORS_ORIGINS` to match the frontend origin exactly and restart the backend.

4. **Scanned PDFs or images show empty extracted fields**
   - **Cause:** The `tesseract-ocr` system package is not installed in the runtime environment.
   - **Fix:** Rebuild the backend Docker image (`docker compose build backend`) or install `tesseract-ocr` locally.

5. **OTP email hangs on cloud hosts (e.g., Render Free tier)**
   - **Cause:** Many free cloud tiers block outbound SMTP port `587`.
   - **Fix:** Use Resend (`SMTP_HOST=smtp.resend.com`, `SMTP_PASSWORD=re_...`), which routes over HTTPS port `443`.

6. **Port `5173` or `8000` already in use**
   - **Cause:** Another process or previous server instance is holding the port.
   - **Fix:**
     - macOS/Linux: `lsof -i :8000` then `kill -9 <PID>`
     - Windows: `netstat -ano | findstr :8000` then `taskkill /PID <PID> /F`

---

## License & Acknowledgments

AfterBuy is built for consumers and developers who want an accurate, deterministic, and privacy-respecting way to manage purchases, warranties, and refund reconciliation.

This project is actively maintained—additional features and improvements will be added in future updates. Feel free to open issues or contribute to the repository!
