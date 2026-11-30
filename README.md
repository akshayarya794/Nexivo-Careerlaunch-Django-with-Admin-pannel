# CareerLaunch — Nexivo Technology EdTech & Virtual Internship Platform

<div align="center">

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1-092E20?style=for-the-badge&logo=django&logoColor=white)
![Uvicorn](https://img.shields.io/badge/ASGI-Uvicorn-499848?style=for-the-badge&logo=gunicorn&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Production-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![Razorpay](https://img.shields.io/badge/Payments-Razorpay_Webhooks-02042B?style=for-the-badge&logo=razorpay&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-139%2F139_Passing-2EA44F?style=for-the-badge)
![Render](https://img.shields.io/badge/Deploy-Render_Free_Tier-46E3B7?style=for-the-badge&logo=render&logoColor=black)

**A production-hardened full-stack EdTech & Virtual Internship Platform featuring domain-based learning paths, project submissions, live classes, QR-verified certificates, zero-trust media protection, and idempotent Razorpay webhook billing.**

</div>

---

## 🎯 Why This Project Stands Out (Engineering Highlights)

| Engineering Pillar | Implementation Details |
|---|---|
| **Idempotent Payment & Webhook Engine** | Server-side price calculation from active `Plan` records, pre-checkout `Order` persistence, cryptographic **HMAC-SHA256** webhook signature verification (`/payments/webhook/`), `WebhookEvent` deduplication, and atomic `select_for_update()` row-level locking in `fulfill_order()` to eliminate double-extension race conditions. |
| **Automated Refund & Reconciliation** | Webhook-driven (`refund.created`, `refund.processed`) and admin-triggered `process_refund()` immediately revokes `Enrollment.is_active`, paired with a `reconcile_payments` CLI command for stale pending orders. |
| **Zero-Trust Private Media Protection** | Unauthenticated `/media/` directory traversal is blocked via `protected_media_serve`. Study materials, student resumes, and project submissions are served exclusively through authorized `FileResponse` views enforcing ownership or active enrollment. |
| **XSS & Embed Hardening** | Strict HTTPS video embed allowlisting (`validate_video_embed_url` & `to_embed_url` template filter) with Django autoescaping preserved across all templates. |
| **High-Confidence Test Coverage** | **139/139 automated tests passing**, including **30 security regression tests** (`core/tests_security.py`) and **11 payment/webhook idempotency tests** (`payments/tests_webhook_and_security.py`). |

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    Client["Student / Mentor / Admin Browser"] -->|HTTPS| Edge["Render / Reverse Proxy"]
    Edge -->|ASGI| Uvicorn["Uvicorn Workers<br/>(careerlaunch_project.asgi)"]
    Uvicorn -->|Static Assets| WhiteNoise["WhiteNoise<br/>(CompressedManifestStaticFiles)"]
    Uvicorn -->|App Routing| Django["Django 6.1 Modular Apps"]

    subgraph Core_Apps ["10 Modular Django Applications"]
        direction LR
        A1["accounts<br/>(Auth & Email OTP)"]
        A2["domains<br/>(Courses, Modules, Lessons)"]
        A3["internships<br/>(Tasks & Submissions)"]
        A4["payments<br/>(Orders, Webhooks, Refunds)"]
        A5["certificates<br/>(PDF & QR Verification)"]
        A6["materials & live_classes<br/>& career_services & dashboard_admin"]
    end

    Django --> Core_Apps
    Core_Apps -->|ORM / select_for_update| DB[("PostgreSQL (Prod)<br/>SQLite (Dev)")]
    Core_Apps -->|Authorized FileResponse| Media["Protected Media /<br/>AWS S3 / R2"]
    A4 <-->|Orders API + HMAC Webhooks| Razorpay["Razorpay Gateway"]
    A1 & A4 -->|SMTP TLS| Email["Brevo / SMTP Server"]
```

---

## 💳 Idempotent Payment & Webhook Integrity Flow

Prevents client-side price tampering, duplicate browser callbacks, and race-condition double duration extensions:

```mermaid
sequenceDiagram
    autonumber
    actor Student
    participant View as Checkout / Verify Views
    participant Service as payments/services.py<br/>(atomic + select_for_update)
    participant DB as PostgreSQL / SQLite
    participant RZP as Razorpay API & Webhook

    Student->>View: POST /payments/checkout/<plan_id>/
    View->>DB: Read Plan.price on server & create Order (status='pending')
    View->>RZP: Create Razorpay Order (server-computed paise)
    RZP-->>Student: Open Razorpay Checkout Modal

    par Browser Callback & Asynchronous Webhook
        Student->>View: POST /payments/verify/ (payment_id, signature)
        View->>Service: Verify ownership & signature -> fulfill_order()
    and
        RZP->>View: POST /payments/webhook/ (X-Razorpay-Signature)
        View->>View: Verify HMAC-SHA256 & deduplicate WebhookEvent(event_id)
        View->>Service: fulfill_order(order, source='webhook')
    end

    Service->>DB: SELECT ... FOR UPDATE on Order
    alt Order status != 'paid'
        Service->>DB: Mark Order 'paid' & activate/extend Enrollment
    else Order status == 'paid' (Duplicate Call)
        Service-->>View: Return already_processed (No double extension)
    end

    Note over RZP,DB: On refund.created / refund.processed -> process_refund() sets Order='refunded' & Enrollment.is_active=False
```

---

## 🔒 Zero-Trust Protected Media & Access Control Flow

```mermaid
flowchart LR
    Req["Incoming File Request"] --> Route{"Route Type"}
    Route -->|"/media/* direct hit"| Block["protected_media_serve<br/>403 Forbidden / Auth Check"]
    Route -->|"/materials/download/<id>/"| Mat["Check Auth + Active Domain Enrollment"]
    Route -->|"/career-services/resume/<id>/"| Res["Check Auth + Owner OR Staff"]
    Route -->|"/internships/submission/<id>/"| Sub["Check Auth + Owner OR Staff"]

    Mat & Res & Sub -->|Authorized| Stream["Django FileResponse<br/>(S3 Signed URL or Protected Stream)"]
    Mat & Res & Sub -->|Unauthorized| Deny["403 Forbidden / Redirect to Login"]
```

---

## 🗄️ Core Domain Data Model

```mermaid
erDiagram
    USER ||--|| PROFILE : has
    USER ||--o{ ORDER : places
    USER ||--o{ ENROLLMENT : holds
    USER ||--o{ PROJECT_SUBMISSION : submits
    USER ||--o{ CERTIFICATE : earns

    PLAN ||--o{ ORDER : priced_by
    PLAN ||--o{ ENROLLMENT : grants
    ORDER ||--o| REFUND : may_have
    DOMAIN ||--o{ COURSE : contains
    COURSE ||--o{ MODULE : contains
    MODULE ||--o{ LESSON : contains
    DOMAIN ||--o{ INTERNSHIP_PROGRAM : offers
    INTERNSHIP_PROGRAM ||--o{ TASK : defines
    TASK ||--o{ PROJECT_SUBMISSION : receives
```

---

## ✨ Key Features

- **Student Learning Portal**: Domain catalog, structured Course -> Module -> Lesson progression, embed-safe video lessons, and downloadable study notes.
- **Virtual Internship Engine**: Weekly domain tasks, gated project submissions, mentor review queue, feedback delivery, and completion tracking.
- **Live Classes & Career Services**: Scheduled live sessions, resume upload & mentor review workflow, and private file downloads.
- **Public Certificate Verification**: Dynamic PDF & QR code certificate generation with public verification lookup (`/certificates/verify/`).
- **Custom Admin & Analytics Dashboard (`/dashboard-admin/`)**: Revenue analytics, 360-degree student directory, submission review, and email dispatcher.
- **Account Security**: Email OTP verification, inactive session enforcement, HTTPS/CSRF/HSTS production hardening.

---

## 🚀 Deploy on Render (Free Plan)

This repository includes [`render.yaml`](render.yaml) and [`build.sh`](build.sh) pre-configured for **Render's Free Plan** (Web Service + Free PostgreSQL).

### Option A: One-Click Blueprint Deployment (Recommended)
1. Push this repository to your GitHub account.
2. Log in to [Render](https://render.com) -> **New +** -> **Blueprint**.
3. Connect your GitHub repository — Render automatically detects `render.yaml`.
4. Fill in the prompted secret environment variables (`RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, and optional SMTP credentials).
5. Click **Apply** — Render provisions the PostgreSQL database, runs `./build.sh` (`pip install`, `collectstatic`, `migrate`), and starts Uvicorn.

### Option B: Manual Web Service on Render Free Tier
1. Create a **Free PostgreSQL** database on Render and copy its **Internal Database URL**.
2. Create a **New Web Service** connected to your GitHub repo:
   - **Runtime**: `Python 3`
   - **Build Command**: `./build.sh`
   - **Start Command**: `uvicorn careerlaunch_project.asgi:application --host 0.0.0.0 --port $PORT --workers 2`
   - **Plan**: `Free`
3. Add the required Environment Variables in Render:
   - `SECRET_KEY`: *(generate a strong 50+ char random value)*
   - `DEBUG`: `False`
   - `ALLOWED_HOSTS`: `.onrender.com,localhost`
   - `CSRF_TRUSTED_ORIGINS`: `https://*.onrender.com`
   - `DATABASE_URL`: *(your Render PostgreSQL Internal URL)*
   - `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` / `RAZORPAY_WEBHOOK_SECRET`
   - `RAZORPAY_LIVE_MODE`: `False` *(switch to `True` only with live Razorpay keys)*

---

## 💻 Local Development Setup

### 1. Clone & Create Virtual Environment
```bash
git clone <your-github-repo-url>
cd careerlaunch

python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment & Database
```bash
cp .env.example .env
python manage.py migrate
python seed_content.py
python manage.py createsuperuser
python manage.py collectstatic --no-input
```

### 3. Start Uvicorn ASGI Server
```bash
python -m uvicorn careerlaunch_project.asgi:application --host 127.0.0.1 --port 8000 --reload
```
- **Homepage**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Admin Dashboard**: [http://127.0.0.1:8000/dashboard-admin/](http://127.0.0.1:8000/dashboard-admin/)
- **Django Admin**: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## 🧪 Testing & Verification

Run the full automated regression suite (139 tests) or targeted security/payment suites:

```bash
# Full test suite (139 tests)
python manage.py test

# Security regression suite (30 tests: private media, RBAC, XSS/embed validation)
python manage.py test core.tests_security

# Payment & webhook integrity suite (11 tests: HMAC, idempotency, refunds, reconciliation)
python manage.py test payments.tests_webhook_and_security

# Production deployment check
python manage.py check --deploy
```

---

## 🔑 Environment Variables Reference

| Variable | Required in Prod | Default | Description |
|---|---|---|---|
| `SECRET_KEY` | **Yes** | Dev key | Strong, unique 50+ character secret key |
| `DEBUG` | **Yes** | `False` | Must be `False` in production |
| `ALLOWED_HOSTS` | **Yes** | `127.0.0.1,localhost` | Comma-separated hostnames (e.g. `.onrender.com`) |
| `CSRF_TRUSTED_ORIGINS` | **Yes** | `[]` | Trusted HTTPS origins (e.g. `https://*.onrender.com`) |
| `DATABASE_URL` | **Yes** | `sqlite:///db.sqlite3` | PostgreSQL connection URI on Render |
| `RAZORPAY_KEY_ID` | **Yes** | `""` | Razorpay API Key ID (`rzp_test_...` / `rzp_live_...`) |
| `RAZORPAY_KEY_SECRET` | **Yes** | `""` | Razorpay API Key Secret |
| `RAZORPAY_WEBHOOK_SECRET` | **Yes** | `""` | Razorpay Webhook HMAC-SHA256 Secret |
| `RAZORPAY_LIVE_MODE` | No | `False` | Enables strict server-to-server payment fetch verification |
| `USE_S3` | No | `False` | Enable AWS S3 / Cloudflare R2 for persistent media |
| `EMAIL_HOST` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | No | Console fallback | SMTP configuration (Brevo / SendGrid / SES) |
