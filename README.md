# Finance App

> Personal finance management web application built with Django 6 — income, expenses, Bitcoin portfolio, savings goals, budgets, recurring transactions, AI advisor, 2FA, multi-currency, and one-click Railway deployment.

---

## Table of Contents

1. [Features](#features)
2. [Tech Stack](#tech-stack)
3. [Project Structure](#project-structure)
4. [Data Models](#data-models)
5. [Local Development](#local-development)
6. [Running Tests](#running-tests)
7. [Deployment — Railway](#deployment--railway)
8. [Environment Variables](#environment-variables)
9. [Key Formulas](#key-formulas)
10. [Security](#security)
11. [Troubleshooting](#troubleshooting)
12. [License](#license)

---

## Features

| Module | Description |
|--------|-------------|
| 👤 **Users** | Registration, login, profile, light/dark theme, 2FA (TOTP), email verification, password reset, audit log |
| 💰 **Income** | Log income by category, filter by month/year/category, export to CSV and PDF |
| 💸 **Expenses** | Track expenses by category, same filters and exports as income |
| ₿ **Bitcoin** | Buy/sell transactions with FIFO profit calculation, auto price fetch from CoinGecko, portfolio ROI, export to CSV and PDF |
| 🎯 **Goals** | Savings goals with contribution history, progress bar, PDF export |
| 📊 **Budgets** | Monthly spending limits per category with real-time usage tracking |
| 🔁 **Recurring** | Automated recurring income/expense transactions (monthly, weekly, biweekly) |
| 📤 **Import / Export** | Import transactions from CSV (income/expense/BTC auto-detection), export everything to a multi-sheet Excel file |
| 🤖 **AI Advisor** | Floating chat widget powered by Claude (Anthropic) with personalized financial alerts on the dashboard |
| 📈 **Dashboard** | Integrated summary with Chart.js charts (income vs expenses, category breakdown), BTC portfolio, goals, recent transactions |
| 🔐 **Security** | Rate limiting, CSRF, HSTS, secure cookies, XFrame deny, content-type nosniff, referrer policy, 2FA TOTP |
| 🌍 **Multi-currency** | 10 currencies supported (USD, MXN, EUR, GBP, CAD, ARS, COP, CLP, PEN, BRL) with live exchange rates cached 6h |
| 🎭 **Demo mode** | One-click demo login with pre-loaded sample data |
| 📊 **Admin analytics** | Staff-only usage dashboard — page views, time per view per user, daily activity heatmap |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | Django 6.0.2 |
| Database | PostgreSQL 16 |
| Cache | Redis 7 |
| Web server | Gunicorn + WhiteNoise |
| Reverse proxy | Nginx 1.25 (Docker stack) |
| Frontend | Bootstrap 5.3 + Chart.js + Bootstrap Icons |
| PDF generation | xhtml2pdf + ReportLab |
| Excel export | openpyxl |
| AI | Anthropic claude-sonnet-4-5 |
| 2FA | TOTP (RFC 6238) — pure stdlib, no external deps |
| Monitoring | Sentry SDK |
| Containerization | Docker + Docker Compose |
| Deployment | Railway (recommended free tier) |
| Python | 3.12 |

---

## Project Structure

```
finance_app/
├── manage.py
├── requirements.txt
├── Dockerfile                        # Production Docker image
├── Dockerfile.railway                # Railway-specific build
├── docker-compose.yml                # Full stack: Django + Postgres + Redis + Nginx + Certbot + Cron
├── railway.toml                      # Railway deployment config
├── .env.example                      # Environment variable template (local)
├── .env.railway                      # Railway variables reference
├── Makefile                          # Developer shortcuts (35+ commands)
│
├── finance_app/                      # Django project config
│   ├── settings/
│   │   ├── base.py                   # Shared settings
│   │   ├── development.py            # Local dev (SQLite or Postgres)
│   │   └── production.py             # Production (Postgres required, all security headers)
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
├── core/                             # Shared utilities
│   ├── models.py                     # PageView, SystemLog
│   ├── views.py                      # Home redirect, error handlers, CSV import, XLSX export, admin analytics API
│   ├── middleware.py                 # RequestIDMiddleware, RequestTimingMiddleware, PageViewMiddleware
│   ├── utils.py                      # validate_amount, validate_date, apply_standard_filters, invalidate_dashboard_cache
│   ├── constants.py                  # Global limits and error messages
│   ├── ratelimit.py                  # Custom rate limiting (no external dependencies)
│   ├── currency.py                   # Multi-currency conversion via frankfurter.app (6h cache)
│   ├── importers.py                  # CSV importer with header-based type detection
│   ├── exporters.py                  # Multi-sheet XLSX exporter (5 sheets)
│   ├── health.py                     # /health/ and /health/detailed/ endpoints
│   ├── notifications.py              # Weekly email summary
│   ├── templatetags/
│   │   ├── decimal_format.py         # currency_format, percentage_format, decimal_us_format
│   │   └── currency_tags.py          # to_currency, currency_symbol, currency_code
│   └── management/commands/
│       ├── load_demo_data.py         # Loads sample financial data for any user
│       └── send_weekly_summary.py    # Weekly email digest
│
├── users/                            # Authentication and profiles
│   ├── models.py                     # Custom User: theme, currency, 2FA TOTP fields, email verification
│   ├── views.py                      # Register, login, logout, profile, 2FA setup/verify/disable, demo login
│   ├── forms.py                      # UserRegisterForm, UserLoginForm, ChangePasswordForm, CurrencyForm
│   ├── services.py                   # toggle_theme, send_verification_email
│   ├── totp.py                       # Pure-stdlib TOTP: generate, verify, QR data URL
│   └── migrations/                   # 4 migrations
│
├── dashboard/                        # Main overview
│   ├── views.py                      # overview, dashboard PDF export
│   └── services.py                   # get_dashboard_context (aggregates all data)
│
├── income/                           # Income management
│   ├── models.py                     # Income model
│   ├── views.py                      # List (filters + pagination), CRUD, CSV/PDF export
│   └── forms.py                      # IncomeForm with validation
│
├── expenses/                         # Expense management
│   ├── models.py                     # Expense model
│   ├── views.py                      # Same structure as income
│   └── forms.py                      # ExpenseForm
│
├── investments/                      # Bitcoin portfolio
│   ├── models.py                     # BitcoinTransaction, BitcoinMarketPrice
│   ├── views.py                      # List (filters), create (3 input modes), delete, price update, CSV/PDF export
│   ├── forms.py                      # BitcoinTransactionForm with FIFO sell validation
│   └── services.py                   # get_portfolio_metrics, FIFO profit, CoinGecko price fetch
│
├── goals/                            # Savings goals
│   ├── models.py                     # Goal, GoalContribution
│   ├── views.py                      # CRUD, contribute, contributions history, PDF export
│   └── forms.py                      # GoalForm, GoalContributionForm
│
├── budgets/                          # Monthly budgets
│   ├── models.py                     # Budget (category + month + year + limit)
│   ├── views.py                      # List with live spending percentage, CRUD
│   └── forms.py                      # BudgetForm
│
├── recurring/                        # Recurring transactions
│   ├── models.py                     # RecurringTransaction (monthly/weekly/biweekly)
│   ├── views.py                      # CRUD + manual run trigger
│   ├── services.py                   # process_recurring_for_user, process_all_recurring
│   └── management/commands/
│       └── process_recurring.py      # Run daily via cron: python manage.py process_recurring
│
├── ai_advisor/                       # AI financial advisor (Claude)
│   ├── views.py                      # chat_message (AJAX, 20/h rate limit), load_alerts, refresh_alerts
│   └── services.py                   # build_financial_context, _call_anthropic, get_ai_alerts (30min cache)
│
├── static/css/style.css              # Custom styles
├── templates/base.html               # Base template (navbar, desktop sidebar, mobile offcanvas)
│
├── docker/
│   ├── entrypoint.sh                 # Standard entrypoint (wait for DB, migrate, start Gunicorn)
│   ├── entrypoint.railway.sh         # Railway entrypoint (parses DATABASE_URL, collectstatic at runtime)
│   ├── nginx/                        # Nginx config with SSL, gzip, security headers, rate limiting
│   ├── postgres/init.sql             # DB initialization script
│   └── scripts/backup.sh            # Automated PostgreSQL backup with S3 upload support
│
└── tests/                            # Test suite — 82 tests, 0 failures
    ├── test_btc.py
    ├── test_budgets.py
    ├── test_currency.py
    ├── test_dashboard.py
    ├── test_goals.py
    ├── test_importers.py
    ├── test_invalid_sell.py
    ├── test_recurring.py
    ├── test_roi.py
    └── test_views_auth.py
```

---

## Data Models

### User
Extends Django's `AbstractUser`:

| Field | Type | Notes |
|-------|------|-------|
| `theme` | `CharField` | `"light"` or `"dark"`, default `"light"` |
| `email_verified` | `BooleanField` | Set to true after email verification link |
| `currency` | `CharField` | ISO code, 10 options, default `"USD"` |
| `totp_secret` | `CharField` | Base32 TOTP secret |
| `totp_enabled` | `BooleanField` | Whether 2FA is active for this account |

### Income / Expense
Both share the same shape:

| Field | Type | Notes |
|-------|------|-------|
| `user` | `ForeignKey(User)` | Owner — always filtered in every query |
| `amount` | `Decimal(14,2)` | USD, must be > 0 |
| `category` | `CharField` | Free text |
| `description` | `CharField` | Free text |
| `date` | `DateField` | Cannot be in the future |

### BitcoinTransaction

| Field | Type | Notes |
|-------|------|-------|
| `transaction_type` | `CharField` | `"BUY"` or `"SELL"` |
| `usd_amount` | `Decimal(14,2)` | USD invested/received |
| `btc_amount` | `Decimal(18,8)` | BTC quantity, 8-decimal precision |
| `commission_usd` | `Decimal(14,2)` | Exchange fee, default 0 |
| `btc_price_at_transaction` | `Decimal(14,2)` | BTC/USD price at time of trade |
| `date` | `DateField` | Trade date |

SELL transactions validate that `btc_amount ≤ available BTC balance` using FIFO accounting.

### Goal / GoalContribution

| Field | Type | Notes |
|-------|------|-------|
| `title` | `CharField` | Goal name |
| `target_amount` | `Decimal(14,2)` | Amount to reach |
| `current_amount` | `Decimal(14,2)` | Accumulated via contributions |
| `target_date` | `DateField` | Must be in the future |
| `is_completed` | `BooleanField` | Auto-set when current ≥ target |

### Budget

| Field | Type | Notes |
|-------|------|-------|
| `category` | `CharField` | Must match your expense category names for tracking to work |
| `amount` | `Decimal(14,2)` | Monthly spending limit |
| `month` | `IntegerField` | 1–12 |
| `year` | `IntegerField` | e.g. 2026 |

### RecurringTransaction

| Field | Type | Notes |
|-------|------|-------|
| `name` | `CharField` | e.g. "Netflix", "Salary" |
| `type` | `CharField` | `"income"` or `"expense"` |
| `frequency` | `CharField` | `"monthly"`, `"weekly"`, `"biweekly"` |
| `day_of_month` | `IntegerField` | 1–28 (for monthly recurrences) |
| `start_date` | `DateField` | When the recurrence begins |
| `end_date` | `DateField` | Optional — leave blank for indefinite |
| `is_active` | `BooleanField` | Toggle without deleting |

---

## Local Development

### Prerequisites

- Python 3.12+
- PostgreSQL 14+ (or use SQLite for quick local dev — set `USE_SQLITE=True` in `.env`)
- Redis (optional — the app falls back to local memory cache if unavailable)

### Setup

```bash
# 1. Clone the repository and create a virtual environment
git clone https://github.com/YOUR_USER/finance-app.git
cd finance-app
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables
cp .env.example .env
# Edit .env — at minimum set DJANGO_SECRET_KEY

# 4. Run migrations
python manage.py migrate --settings=finance_app.settings.development

# 5. Load demo data (optional but recommended)
python manage.py load_demo_data --username demo --settings=finance_app.settings.development
# Then log in with: demo / demo1234

# 6. Start the development server
python manage.py runserver --settings=finance_app.settings.development
```

Open `http://localhost:8000`.

### Docker (full stack)

```bash
cp .env.example .env   # fill in all required values
docker compose up -d
docker compose exec web python manage.py load_demo_data --username demo
```

### Useful Makefile commands

```bash
make run      # Start development server
make test     # Run the full test suite
make migrate  # Apply pending migrations
make demo     # Load demo data for user 'demo'
make shell    # Open Django interactive shell
make logs     # Tail application logs
make backup   # Run a PostgreSQL backup
```

---

## Running Tests

```bash
# All 82 tests
python manage.py test --settings=finance_app.settings.development

# Specific module
python manage.py test tests.test_btc --settings=finance_app.settings.development

# With output
python manage.py test --verbosity=2 --settings=finance_app.settings.development
```

Expected result: **82 tests, 0 failures, 0 errors**.

---

## Deployment — Railway

Railway is the recommended free-tier platform. It provides PostgreSQL + Redis + automatic HTTPS within the $5/month free credit — enough for this app at low traffic.

### Step-by-step

```bash
# 1. Push to a private GitHub repository
git init && git add . && git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USER/finance-app.git
git push -u origin main

# 2. railway.app → New Project → Deploy from GitHub → select repo
# 3. + New → Database → PostgreSQL   (DATABASE_URL injected automatically)
# 4. + New → Database → Redis        (REDIS_URL injected automatically)
# 5. Django service → Variables tab → add all vars from .env.railway
#    For CACHE_URL: paste the value from REDIS_URL
# 6. Generate a secret key:
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# 7. Trigger the first deploy:
git commit --allow-empty -m "Deploy" && git push
```

`railway.toml` and `Dockerfile.railway` handle the rest automatically:
- Parses `DATABASE_URL` into individual `POSTGRES_*` variables
- Waits for PostgreSQL to be ready before starting
- Runs `migrate` on every deploy
- Runs `collectstatic` at container startup
- Binds Gunicorn to the dynamic `$PORT` Railway assigns

### Estimated free credit usage

| Service | ~Cost/month |
|---------|------------|
| Django app (512 MB RAM) | $2.50 |
| PostgreSQL | $1.00 |
| Redis | $0.50 |
| **Total** | **~$4.00** |

---

## Environment Variables

See `.env.railway` for the full reference. Key variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `DJANGO_SECRET_KEY` | ✅ | 50-character random string |
| `DJANGO_ENV` | ✅ | Set to `production` |
| `DJANGO_ALLOWED_HOSTS` | ✅ | e.g. `myapp.up.railway.app` |
| `CSRF_TRUSTED_ORIGINS` | ✅ | e.g. `https://myapp.up.railway.app` |
| `DATABASE_URL` | ✅ | Injected automatically by Railway |
| `CACHE_URL` | ⚠️ | Copy value from Railway's `REDIS_URL` |
| `ANTHROPIC_API_KEY` | ⚠️ | Required for AI advisor and alerts |
| `DJANGO_SUPERUSER_USERNAME` | ⚠️ | Creates admin user on first boot |
| `DJANGO_SUPERUSER_EMAIL` | ⚠️ | Admin email |
| `DJANGO_SUPERUSER_PASSWORD` | ⚠️ | Admin password |
| `APP_BASE_URL` | ⚠️ | Full HTTPS URL — used in email links |
| `TIME_ZONE` | ➖ | Default: `America/Mexico_City` |
| `SENTRY_DSN` | ➖ | Optional Sentry error tracking |
| `SECURE_SSL_REDIRECT` | ➖ | Default: `True` |

---

## Key Formulas

### ROI (Return on Investment)
```
ROI = ((Current Value − Total Invested) / Total Invested) × 100%

Example:
  Bought 1 BTC at $50,000
  Current price: $60,000
  ROI = ((60,000 − 50,000) / 50,000) × 100% = 20%
```

### Average Buy Price
```
Avg Buy Price = Total USD Invested / Total BTC Held

Example:
  Trade 1: 1 BTC at $50,000
  Trade 2: 1 BTC at $60,000
  Avg = $110,000 / 2 BTC = $55,000/BTC
```

### Financial Balance
```
Balance = Total Income − Total Expenses
```

### Goal Progress
```
Progress (%) = (Current Amount / Target Amount) × 100%, capped at 100%
```

### FIFO Profit on SELL
```
Profit = (Sell Price − Avg Cost Basis) × BTC Sold − Commission
```

---

## Security

Measures active in production:

- **Auth**: Bcrypt password hashing, `@login_required` on all data views, TOTP 2FA
- **Rate limiting**: `core/ratelimit.py` — login 10/h per IP, registration 10/h per IP, CSV import 20/h per user, AI chat 20/h per user, demo login 10/h per IP
- **CSRF**: Middleware on all POST endpoints, `CSRF_COOKIE_HTTPONLY`, `CSRF_COOKIE_SECURE`
- **Session**: `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_SAMESITE=Lax`
- **Headers**: `X_FRAME_OPTIONS=DENY`, `SECURE_CONTENT_TYPE_NOSNIFF`, `SECURE_BROWSER_XSS_FILTER`, `SECURE_REFERRER_POLICY=strict-origin-when-cross-origin`
- **HSTS**: 1-year max-age with subdomains and preload in production
- **IDOR prevention**: All querysets always filter by `user=request.user`
- **File uploads**: CSV content validated beyond extension — rejects binary file signatures
- **Health endpoint**: `/health/detailed/` only accessible from internal IPs or staff users
- **Audit log**: Every CREATE/UPDATE/DELETE stored in `SystemLog`, viewable by the user at `/users/audit-log/`

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'django'`
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### `could not translate host name "db" to address`
The app is looking for PostgreSQL via the Docker hostname `db`. Either start Docker Compose or use SQLite locally:
```bash
# In .env
USE_SQLITE=True
```

### `relation "users_user" does not exist`
```bash
python manage.py migrate
```

### Bitcoin price not updating
```bash
python manage.py shell
>>> from investments.services import fetch_and_store_btc_price
>>> fetch_and_store_btc_price()
```
CoinGecko's free tier has rate limits. If it fails, the last stored price is used as a fallback.

### PDF export crashes with `NotImplementedType`
`xhtml2pdf` does not support `@page` sub-rules like `@bottom-center`. The templates use only `size` and `margin` inside `@page`. Page numbers use a fixed-position HTML element with `<pdf:pagenumber>`.

### AI advisor returns 400
Verify `ANTHROPIC_API_KEY` is set and that the model in `ai_advisor/services.py` is `claude-sonnet-4-5`.

### Template `TemplateSyntaxError: Unclosed tag`
Check `templates/base.html` for balanced `{% if %}` / `{% endif %}` and `<nav>` / `</nav>` pairs.

### Viewing logs
```bash
# Development
python manage.py runserver --verbosity=2

# Docker Compose
docker compose logs -f web

# Railway
railway logs
```

---

## License

This project is open source. See the LICENSE file for details.

---

**Version**: 1.0.0 — March 2026
