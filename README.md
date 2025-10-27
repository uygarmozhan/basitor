# Basitor — Multi-Tenant Material Procurement Management (Prototype)

This repository contains the initial scaffold for Basitor, a multi-tenant material procurement system.

What I added in this step
- `requirements.txt` — Python dependencies
- Minimal Django project `basitor/` with base settings
- A tiny `core` app with a health-check view
- `Dockerfile` and `docker-compose.yml` (dev compose)
- `.env.example`, `.gitignore`, and README

Quick start (Windows PowerShell)

1. Create a virtual environment and install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and update values

3. Run migrations and start development server

```powershell
python manage.py migrate
python manage.py runserver
```

Docker (dev)

```powershell
docker-compose up --build
```

What's next
- Implement tenant middleware and base models (multi-tenancy foundation).

If you'd like, I can run initial tests or continue implementing the tenant middleware now.