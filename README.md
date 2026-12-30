# NavaKart — Online Shopping System

A secure, responsive full-stack e-commerce web application built with **Python 3**, **Flask** (app factory + Blueprints), **Jinja2**, **vanilla JavaScript**, and **MySQL 8** (SQLAlchemy + PyMySQL). All prices are in **Indian Rupees (INR, ₹)**.

> **Notice:** This is a student project. Payments (UPI and Card) are simulated demos—no real money is charged, and card numbers / CVVs are never stored or logged.

## Architecture

Layered separation of concerns:

```
routes (blueprints)  >  services (business logic)  >  models (SQLAlchemy ORM)
```

### Folder Structure

```text
online-shop/
├── app/
│   ├── __init__.py          # App factory, error handlers, security headers, logging
│   ├── config.py            # Environment-driven configuration classes
│   ├── extensions.py        # db, login_manager, csrf, limiter instances
│   ├── models/              # 15 normalized (3NF) SQLAlchemy models (Phase 2)
│   ├── services/            # Auth, catalogue, cart, order, payment, report logic
│   ├── blueprints/          # auth, shop, cart, checkout, account, admin, api
│   ├── templates/           # Jinja2 base layouts, macros, and error pages
│   └── static/              # css, js, images, uploads
├── database/                # schema.sql, seed.py (Phase 2)
├── tests/                   # pytest suite (Phase 9)
├── .env.example
├── .gitignore
├── requirements.txt
├── wsgi.py
└── README.md
```

## Quick Start (Local Development)

### 1. Prerequisites
- Python 3.10+
- MySQL 8.0+ (running locally)

### 2. Virtual Environment & Dependencies

Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Environment Configuration
Copy `.env.example` to `.env` and update your secret key and MySQL credentials:

```powershell
Copy-Item .env.example .env
```

Generate a secure `SECRET_KEY`:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### 4. Database Setup (available in Phase 2)
```sql
CREATE DATABASE navakart_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```
Run `database/schema.sql` and `python database/seed.py`.

### 5. Run the Server
```powershell
python wsgi.py
```
Open `http://127.0.0.1:5000` (and `http://127.0.0.1:5000/health`).

## Running Tests (available in Phase 9)
```powershell
pytest -v
```

## Production Deployment (available in Phase 10)
Run with Gunicorn behind an HTTPS reverse proxy (e.g., Nginx with TLS):
```bash
gunicorn -w 4 -b 127.0.0.1:8000 wsgi:app
```
Set `FLASK_ENV=production`, a strong `SECRET_KEY`, and `SESSION_COOKIE_SECURE=true`.
