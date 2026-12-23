# AfterBuy

**Post-Purchase Ownership & Financial Reconciliation Platform**  
*You buy the product. AfterBuy tracks everything that comes after.*

**Live App:** [https://afterbuy-alpha.vercel.app/](https://afterbuy-alpha.vercel.app/)

---

## About The Project

**AfterBuy** consolidates scattered purchase records—invoices, return windows, warranties, refund tracking, maintenance schedules, product recalls, and support requests—into a single ownership workspace.

Instead of relying on generic chat interfaces or manual spreadsheets, AfterBuy separates deterministic business logic from optional language-model assistance:
- **Deterministic Core:** Financial reconciliation, return-deadline math, policy evaluation, state transitions, and reminder scheduling run with deterministic Python services and database constraints.
- **Optional Support Drafting:** When enabled by the user, support message drafting redacts personal details before calling an external model and falls back cleanly to a structured template if no provider key is configured.

---

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router, React Hook Form, Zod, Lucide Icons
- **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.x (async), Alembic, Pydantic v2, PyMuPDF, Tesseract OCR, RapidFuzz, SciPy
- **Databases & Messaging:** PostgreSQL (Neon in production), Redis (Streams, Sorted Sets, Pub/Sub), S3-compatible storage (with local disk fallback)
- **Infrastructure & Testing:** Docker, Docker Compose, Nginx, Vercel (Frontend), Render (Backend & Redis), Pytest, HTTPX, Ruff

---

## Key Features

- **Authentication & Account Controls:** Argon2id password hashing, short-lived JWT access tokens, rotating refresh tokens with reuse detection, Google OAuth, 6-digit email OTP password reset (via Resend HTTPS API / SMTP), JSON data export, and account deletion.
- **Document Center & OCR:** Drag-and-drop upload for PDFs, images (`.png`, `.jpg`, `.webp`), and text invoices with SHA-256 duplicate detection, PyMuPDF text extraction, Tesseract OCR fallback for scanned/image PDFs, and manual field review.
- **Purchase Library:** Search, category/custom-type filtering, ownership status tracking (`ACTIVE`, `RETURNED`, `SOLD`, `DONATED`, `RETIRED`, `ARCHIVED`), linked invoice downloads, and chronological ownership timelines.
- **Warranties & Return Policies:** Editable merchant return policy rules, deterministic return eligibility evaluation (never fabricates missing policies), and warranty tracking with 30-day prior expiration reminders.
- **Refund Reconciliation:** Bank CSV statement import with duplicate row skipping, exact reference matching, configurable weighted similarity scoring, and one-to-one maximum-weight bipartite matching via SciPy (`linear_sum_assignment`), plus manual confirmation for lower-confidence matches.
- **Maintenance & Recall Monitoring:** Recurring service schedules with 3-day prior reminders, service cost records, an annualized Repair vs. Replacement calculator, and exact brand/model recall matching.
- **Support Assistant:** Generates claim checklists, links order/invoice/warranty evidence, provides an editable draft with one-click copy, and requires explicit user approval.

---

## Project Structure

```text
AFTERBUY/
├── backend/
│   ├── app/
│   │   ├── agents/          # Support case drafting, PII redaction, run tracing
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
│   └── tests/               # Unit and integration tests (Pytest + HTTPX)
├── frontend/
│   └── src/                 # React + TypeScript SPA
├── docker-compose.yml       # Local development stack
└── docker-compose.prod.yml  # Production stack (Nginx + Uvicorn + Worker)
```

---

## Local Development

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Generate a `SECRET_KEY` with `openssl rand -hex 32` and set it in `.env`.

2. **Start services and run migrations (Docker):**
   ```bash
   docker compose up -d --build
   docker compose exec backend alembic upgrade head
   ```

3. **Open locally:**
   - **Web App:** `http://localhost:5173`
   - **API Docs:** `http://localhost:8000/api/docs`

4. **Run tests:**
   ```bash
   cd backend && .venv/bin/pytest -v
   cd frontend && npm run build
   ```
