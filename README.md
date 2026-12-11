# NEXORA CRM — AI-Powered Business Management Platform

> **Smarter Business Management** — A full-featured SaaS CRM built for Indian SMBs & MSMEs

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg?style=flat-square)](CONTRIBUTING.md)

---

## Overview

**NEXORA CRM** is a production-ready, multi-tenant SaaS CRM platform designed specifically for **Indian Small & Medium Businesses (SMBs) and MSMEs**. It streamlines the entire business lifecycle — from lead capture to GST-compliant invoicing — with an integrated AI assistant powered by Google Gemini.

NEXORA CRM enables business owners to manage customers, track sales pipelines, send email campaigns, generate GST invoices, and gain actionable insights from AI-driven analytics — all from a single, intuitive dashboard.

---

## Key Features

| Feature | Description |
|---|---|
| 👥 **Customer Management** | Centralised contact book with status tracking, notes, email validation, and unsubscribe management |
| 🎯 **Leads & Pipeline** | Kanban-style sales pipeline with stages (New → Contacted → Qualified → Proposal → Won/Lost), deal values, and priorities |
| 🧾 **Invoicing with GST** | Generate GST-compliant invoices with line items, configurable tax rates, PDF export, and payment status tracking |
| 🤖 **AI Assistant** | Conversational AI (Google Gemini) for business insights, customer summaries, lead scoring advice, and report explanations |
| 📧 **Email Campaigns** | Bulk email campaigns via Brevo (Sendinblue) with open/click tracking and unsubscribe handling |
| 💳 **Subscription Management** | Tiered plan system (Free → Starter → Growth → Business) with Razorpay payment integration and usage limits |
| 🛡️ **Admin Panel** | Super-admin dashboard for user management, support tickets, subscription oversight, and platform analytics |
| 📊 **Reports & Analytics** | Interactive Chart.js dashboards for revenue trends, lead conversion rates, campaign performance, and product sales |
| 📦 **Product/Inventory** | Product catalogue with SKU, pricing, stock quantity, low-stock alerts, and category management |
| 📋 **Follow-ups** | Scheduled follow-up reminders linked to customers or leads with priority and status tracking |
| 🎫 **Support Tickets** | In-app support ticket system for clients with admin response capability |

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.11+ |
| **Web Framework** | Flask 3.0 |
| **ORM** | SQLAlchemy 2.x |
| **Database** | SQLite (dev) / PostgreSQL (production) |
| **Auth** | Flask-Login, Werkzeug password hashing (PBKDF2) |
| **Forms & CSRF** | Flask-WTF |
| **Migrations** | Flask-Migrate (Alembic) |
| **Rate Limiting** | Flask-Limiter |
| **Email** | Brevo (Sendinblue) API |
| **Payments** | Razorpay (test integration) |
| **AI** | Google Gemini API |
| **Charts** | Chart.js |
| **Frontend** | Tailwind CSS, Alpine.js |
| **Production Server** | Gunicorn |

---

## Quick Start (Local Development)

### Prerequisites

- Python 3.11 or higher
- `pip` package manager
- Git

### Setup Steps

**1. Clone the repository and enter the project directory**

```bash
git clone https://github.com/your-org/nexora-crm.git
cd nexora-crm
```

**2. Create a virtual environment**

```bash
python -m venv .venv
```

**3. Activate the virtual environment**

```bash
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

**4. Install dependencies**

```bash
pip install -r requirements.txt
```

**5. Configure environment variables**

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Open `.env` in your editor and fill in the required values (see [Environment Variables](#environment-variables) below). At minimum, set a `SECRET_KEY`.

**6. Initialize the database**

```bash
# Option A: Apply migrations (recommended for existing schema)
flask db upgrade

# Option B: Let seed_data.py create all tables (easiest for fresh start)
python seed_data.py
```

**7. Seed demo data**

```bash
python seed_data.py
```

**8. Start the development server**

```bash
flask run --port 5000
```

**9. Open in your browser**

```
http://localhost:5000
```

---

## Demo Credentials

Use these credentials to explore the platform after seeding demo data:

| Role | Email | Password |
|---|---|---|
| Super Admin | `admin@nexoracrm.in` | `Admin@12345` |
| Demo Business (Apex Electricals) | `demo@apexelectricals.in` | `Demo@12345` |
| Demo Business 2 (Sharma Textiles) | `priya@sharmatextiles.in` | `Client@12345` |

> **Note:** The Super Admin account has access to the full admin panel at `/admin`. Business accounts access the client dashboard at `/client`.

---

## Environment Variables

Copy `.env.example` to `.env` and configure the following variables:

| Variable | Required | Default | Description |
|---|---|---|---|
| `SECRET_KEY` | ✅ Yes | — | Flask session secret key. Use a random 32+ character string in production. |
| `FLASK_ENV` | ✅ Yes | `development` | Flask environment. Set to `production` for live deployment. |
| `DATABASE_URL` | ✅ Yes | `sqlite:///nexora.db` | Database connection URI. Use PostgreSQL URL for production (e.g., `postgresql://user:pass@host/db`). |
| `GEMINI_API_KEY` | ⚠️ AI features | — | Google Gemini API key for the AI assistant. Get one at [aistudio.google.com](https://aistudio.google.com). |
| `BREVO_API_KEY` | ⚠️ Email | — | Brevo (Sendinblue) API key for sending email campaigns. |
| `EMAIL_DEMO_MODE` | No | `True` | When `True`, emails are logged but not actually sent. Set to `False` in production with a valid `BREVO_API_KEY`. |
| `RAZORPAY_KEY_ID` | ⚠️ Payments | — | Razorpay test/live Key ID for payment processing. |
| `RAZORPAY_KEY_SECRET` | ⚠️ Payments | — | Razorpay test/live Key Secret. |
| `RAZORPAY_TEST_MODE` | No | `True` | When `True`, uses Razorpay test keys and sandbox. Set to `False` for live payments. |
| `MAIL_SERVER` | No | — | SMTP server hostname (alternative to Brevo for direct SMTP). |
| `MAIL_PORT` | No | `587` | SMTP port. |
| `MAIL_USERNAME` | No | — | SMTP authentication username. |
| `MAIL_PASSWORD` | No | — | SMTP authentication password. |
| `MAIL_USE_TLS` | No | `True` | Whether to use TLS for SMTP. |
| `SESSION_COOKIE_SECURE` | No | `False` | Set to `True` in production (requires HTTPS). |
| `SESSION_COOKIE_HTTPONLY` | No | `True` | Prevents JavaScript access to session cookies. |
| `WTF_CSRF_ENABLED` | No | `True` | Enable/disable CSRF protection (always `True` in production). |
| `RATELIMIT_DEFAULT` | No | `200/day;50/hour` | Default rate limit for API endpoints. |

### Example `.env` file

```dotenv
# ── Core ──────────────────────────────────────────────
SECRET_KEY=your-super-secret-key-change-this-in-production
FLASK_ENV=development
DATABASE_URL=sqlite:///nexora.db

# ── AI Assistant ───────────────────────────────────────
GEMINI_API_KEY=your-gemini-api-key-here

# ── Email (Brevo) ──────────────────────────────────────
BREVO_API_KEY=your-brevo-api-key-here
EMAIL_DEMO_MODE=True

# ── Payments (Razorpay) ────────────────────────────────
RAZORPAY_KEY_ID=rzp_test_your_key_id
RAZORPAY_KEY_SECRET=your_razorpay_secret
RAZORPAY_TEST_MODE=True
```

---

## Database Commands

```bash
# Initialise migrations folder (first-time setup)
flask db init

# Create a new migration after model changes
flask db migrate -m "add column phone to customers"

# Apply pending migrations to the database
flask db upgrade

# Downgrade one migration step
flask db downgrade

# View migration history
flask db history

# Seed demo data (idempotent — safe to re-run)
python seed_data.py

# Reset database and re-seed from scratch
python seed_data.py --reset
```

---

## Project Structure

```
nexora-crm/
├── app/                          # Main application package
│   ├── __init__.py               # App factory (create_app)
│   ├── models/                   # SQLAlchemy ORM models
│   │   ├── user.py               # User model (auth, plans, roles)
│   │   ├── customer.py           # Customer model
│   │   ├── lead.py               # Lead / sales pipeline model
│   │   ├── product.py            # Product & inventory model
│   │   ├── order.py              # Order & order items model
│   │   ├── invoice.py            # Invoice & invoice items model
│   │   ├── followup.py           # Follow-up reminders model
│   │   ├── support_ticket.py     # Support ticket model
│   │   ├── email_campaign.py     # Email campaign model
│   │   ├── subscription_payment.py # Subscription & payment model
│   │   └── notification.py       # In-app notifications model
│   ├── routes/                   # Flask blueprints
│   │   ├── auth.py               # /auth — Login, register, logout
│   │   ├── client/               # /client — Business user dashboard
│   │   │   ├── customers.py      # Customer CRUD
│   │   │   ├── leads.py          # Lead pipeline management
│   │   │   ├── invoices.py       # Invoice creation & PDF export
│   │   │   ├── orders.py         # Order management
│   │   │   ├── products.py       # Product catalogue
│   │   │   ├── campaigns.py      # Email campaign builder
│   │   │   ├── followups.py      # Follow-up scheduler
│   │   │   ├── reports.py        # Analytics & reports
│   │   │   ├── ai_assistant.py   # AI chat interface
│   │   │   └── subscription.py   # Plan & billing management
│   │   ├── admin/                # /admin — Super admin panel
│   │   │   ├── dashboard.py      # Admin overview & metrics
│   │   │   ├── users.py          # User management
│   │   │   ├── tickets.py        # Support ticket management
│   │   │   └── subscriptions.py  # Subscription management
│   │   └── api/                  # /api — JSON API endpoints
│   │       └── health.py         # Health check endpoints
│   ├── services/                 # Business logic services
│   │   ├── ai_service.py         # Google Gemini AI integration
│   │   ├── email_service.py      # Brevo email sending service
│   │   └── razorpay_service.py   # Razorpay payment service
│   ├── templates/                # Jinja2 HTML templates
│   │   ├── base.html             # Base layout with sidebar
│   │   ├── auth/                 # Login & register pages
│   │   ├── client/               # Client dashboard templates
│   │   └── admin/                # Admin panel templates
│   ├── static/                   # Static assets
│   │   ├── css/
│   │   │   └── app.css           # Custom CSS & Tailwind overrides
│   │   ├── js/                   # JavaScript modules
│   │   └── images/               # Logos, icons, assets
│   └── utils/                    # Utility helpers
│       ├── decorators.py         # Auth & plan limit decorators
│       ├── helpers.py            # Formatting, pagination helpers
│       └── validators.py         # Input validation utilities
├── migrations/                   # Flask-Migrate / Alembic files
│   ├── env.py
│   ├── alembic.ini
│   └── versions/                 # Migration revision files
├── instance/                     # Instance-specific files (gitignored)
│   └── nexora.db                 # SQLite database (dev only)
├── seed_data.py                  # Demo data seeder script
├── run.py                        # Application entry point
├── config.py                     # Configuration classes (Dev/Prod/Test)
├── requirements.txt              # Python dependencies
├── Procfile                      # Heroku/Railway process definition
├── .env                          # Local environment variables (gitignored)
├── .env.example                  # Environment variable template
├── .gitignore                    # Git ignore rules
└── README.md                     # This file
```

---

## Subscription Plans

NEXORA CRM offers tiered plans to suit businesses of all sizes:

| Feature | Free | Starter | Growth | Business |
|---|---|---|---|---|
| **Price (Monthly)** | ₹0 | ₹999 | ₹2,499 | ₹4,999 |
| **Price (Annual)** | ₹0 | ₹9,999/yr | ₹24,999/yr | ₹49,999/yr |
| **Customers** | 50 | 500 | 2,000 | Unlimited |
| **Invoices/month** | 10 | 100 | 500 | Unlimited |
| **Email Campaigns** | ❌ | ✅ | ✅ | ✅ |
| **AI Assistant** | ❌ | ❌ | ✅ | ✅ |
| **Advanced Reports** | ❌ | ❌ | ✅ | ✅ |
| **Priority Support** | ❌ | ❌ | ❌ | ✅ |
| **API Access** | ❌ | ❌ | ❌ | ✅ |
| **Custom Branding** | ❌ | ❌ | ❌ | ✅ |

> Plans are billed in Indian Rupees (INR). Annual plans offer ~17% savings.

---

## API Endpoints

### Health & Status

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health/database` | Database connectivity health check |
| `GET` | `/api/health` | Application health & version info |

### Route Prefixes

| Prefix | Blueprint | Description |
|---|---|---|
| `/auth` | `auth` | Authentication (login, register, logout, password reset) |
| `/client` | `client` | Business user dashboard & all CRM features |
| `/admin` | `admin` | Super admin panel (admin role required) |
| `/api` | `api` | JSON API endpoints |

### Sample Responses

```json
// GET /api/health/database
{
  "status": "ok",
  "database": "connected",
  "timestamp": "2026-11-19T08:00:00Z"
}
```

---

## Production Deployment

### Deploy to Render

**Render** is the recommended platform for deploying NEXORA CRM.

1. **Connect your GitHub repository** at [render.com](https://render.com) → New Web Service → Connect repo

2. **Configure the service:**

   | Setting | Value |
   |---|---|
   | **Environment** | Python 3 |
   | **Build Command** | `pip install -r requirements.txt` |
   | **Start Command** | `gunicorn run:app --workers 2 --bind 0.0.0.0:$PORT --timeout 120 --preload` |

3. **Add a PostgreSQL database:**
   - Render Dashboard → New → PostgreSQL
   - Copy the **Internal Database URL** and set it as `DATABASE_URL`

4. **Set environment variables** in Render Dashboard → Environment:

   ```
   FLASK_ENV=production
   SECRET_KEY=<generate-a-32+-char-random-string>
   DATABASE_URL=<your-render-postgres-internal-url>
   SESSION_COOKIE_SECURE=True
   GEMINI_API_KEY=<your-key>
   BREVO_API_KEY=<your-key>
   EMAIL_DEMO_MODE=False
   RAZORPAY_KEY_ID=<your-key>
   RAZORPAY_KEY_SECRET=<your-secret>
   RAZORPAY_TEST_MODE=False
   ```

5. **Run migrations** after first deploy via Render Shell:

   ```bash
   flask db upgrade
   python seed_data.py
   ```

---

### Deploy to Railway

1. Install [Railway CLI](https://docs.railway.app/develop/cli): `npm install -g @railway/cli`
2. Login: `railway login`
3. Initialise project: `railway init`
4. Add PostgreSQL plugin from Railway Dashboard
5. Set environment variables: `railway variables set KEY=value`
6. Deploy: `railway up`
7. Railway auto-detects the `Procfile` and uses the gunicorn command.

---

### Environment for Production

```dotenv
FLASK_ENV=production
SECRET_KEY=<minimum-32-character-random-string>
DATABASE_URL=postgresql://user:password@host:5432/nexora_db
SESSION_COOKIE_SECURE=True
SESSION_COOKIE_HTTPONLY=True
WTF_CSRF_ENABLED=True
EMAIL_DEMO_MODE=False
RAZORPAY_TEST_MODE=False
```

**Generate a secure `SECRET_KEY`:**

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

---

## Security Features

NEXORA CRM is built with security best practices baked in:

| Security Control | Implementation |
|---|---|
| **CSRF Protection** | Flask-WTF CSRF tokens on every form submission |
| **Password Hashing** | Werkzeug PBKDF2-SHA256 (industry-standard, salted) |
| **Role-Based Access Control** | `admin` and `client` roles enforced at every route via decorators |
| **Multi-Tenant Isolation** | Every database query is scoped by `business_id` — users never see other tenants' data |
| **Rate Limiting** | Flask-Limiter on auth endpoints and API routes to prevent brute-force |
| **Secure Cookies** | `HttpOnly`, `SameSite=Lax`, and `Secure` (production) cookie flags |
| **Input Validation** | Server-side validation on all form inputs with WTForms validators |
| **SQL Injection Prevention** | SQLAlchemy ORM parameterised queries throughout |
| **Sensitive Data** | API keys and secrets stored only in environment variables, never in code |

---

## Demo Data

Running `python seed_data.py` populates the database with realistic Indian business demo data:

| Entity | Count | Details |
|---|---|---|
| **Admin User** | 1 | Super admin account |
| **Business Accounts** | 2 | Apex Electricals, Sharma Textiles |
| **Customers** | 60+ | Mix of active, inactive, and unsubscribed contacts |
| **Products** | 30 | Across multiple categories with realistic Indian pricing |
| **Leads** | 60 | Spread across all pipeline stages with deal values |
| **Orders** | 100 | With order items and payment statuses |
| **Invoices** | 50 | GST-inclusive invoices across Draft/Pending/Paid statuses |
| **Follow-ups** | 50 | Linked to customers and leads |
| **Email Campaigns** | 8 | With open/click statistics |
| **Subscription History** | Multiple | Payment records for both business accounts |
| **Support Tickets** | 10 | Open, in-progress, and resolved tickets |
| **Notifications** | Auto | Generated for key events |

The seeder is **fully idempotent** — it checks for existing records before inserting, so it is safe to re-run without creating duplicates. Use `--reset` to wipe and re-seed from scratch.

---

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-flask coverage

# Run tests
pytest

# Run with coverage report
coverage run -m pytest
coverage report -m
```

### Code Style

```bash
# Format code
pip install black isort
black app/
isort app/

# Lint
pip install flake8
flake8 app/ --max-line-length=100
```

### Adding a New Feature

1. Create the model in `app/models/`
2. Add a migration: `flask db migrate -m "add your feature"`
3. Apply it: `flask db upgrade`
4. Create the blueprint/routes in `app/routes/`
5. Register the blueprint in `app/__init__.py`
6. Add templates in `app/templates/`

---

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m "feat: add your feature"`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## License

```
MIT License

Copyright (c) 2026 NEXORA CRM

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

<div align="center">
  <strong>Built with ❤️ for Indian SMBs & MSMEs</strong><br/>
  <a href="http://localhost:5000">Local Dev</a> · <a href="https://github.com/your-org/nexora-crm">GitHub</a> · <a href="https://nexoracrm.in">Website</a>
</div>
