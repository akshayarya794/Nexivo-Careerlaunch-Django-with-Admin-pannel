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

## NAXIVO (USER) Screenshots
<img width="1237" height="848" alt="Screenshot 2026-12-01 020938" src="https://github.com/user-attachments/assets/cdbea9f6-8e15-4101-8942-00c66f4f5dee" />
<img width="851" height="862" alt="Screenshot 2026-12-01 021011" src="https://github.com/user-attachments/assets/283bb95e-0790-4c34-aa45-d64cd98ba18d" />
<img width="1687" height="877" alt="Screenshot 2026-12-01 021040" src="https://github.com/user-attachments/assets/84fe2190-b194-4d06-ac16-7b402416ebea" />
<img width="1383" height="848" alt="Screenshot 2026-12-01 021118" src="https://github.com/user-attachments/assets/420c3095-891c-4b30-8c4f-1d47c14ac466" />
<img width="1168" height="867" alt="Screenshot 2026-12-01 021138" src="https://github.com/user-attachments/assets/74971a95-9e24-47eb-8eeb-ce106dd43ef1" />
<img width="1387" height="747" alt="Screenshot 2026-12-01 021154" src="https://github.com/user-attachments/assets/df5d83f6-2918-4bf4-a0ed-0ca7024f6248" />

## NAXIVO (ADMIN) Screenshots
<img width="1507" height="872" alt="Screenshot 2026-12-01 014620" src="https://github.com/user-attachments/assets/caa4a2c9-1663-4071-8300-4c34e5a20700" />
<img width="687" height="872" alt="Screenshot 2026-12-01 014656" src="https://github.com/user-attachments/assets/8f78de3b-4bcd-48d6-a795-6cacf6eab101" />
<img width="1105" height="858" alt="Screenshot 2026-12-01 014718" src="https://github.com/user-attachments/assets/b38557b1-e5d5-4de8-b72c-874f5980e222" />
<img width="1150" height="862" alt="Screenshot 2026-12-01 014732" src="https://github.com/user-attachments/assets/5f846399-2dd8-48e9-8f2b-c4bf98527ba5" />
<img width="1127" height="766" alt="Screenshot 2026-12-01 014749" src="https://github.com/user-attachments/assets/7f2d6b1f-95eb-4748-ad88-716167525ab0" />
<img width="1170" height="501" alt="Screenshot 2026-12-01 014759" src="https://github.com/user-attachments/assets/8f705c42-db73-496a-82d7-03fe937ed80f" />
<img width="1121" height="680" alt="Screenshot 2026-12-01 014808" src="https://github.com/user-attachments/assets/0dae0566-07c6-4de7-94b2-b24eeaf58914" />
<img width="862" height="862" alt="Screenshot 2026-12-01 015401" src="https://github.com/user-attachments/assets/ed933908-3def-4628-a587-9b4e4a848718" />
<img width="1162" height="865" alt="Screenshot 2026-12-01 014823" src="https://github.com/user-attachments/assets/612b6351-cf34-4fb8-8e52-d412d665d121" />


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
- 

Student Demo Account

Username or Email:student@e2e.com
Password: StudentPass123!

2. Admin / Staff Demo Account (Superuser)
  
admin@e2e.com
Password: AdminPass123!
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
