# Updater Auth API

Minimal FastAPI service that validates updater access by calling the Supabase Postgres function `public.validate_updater_access`.

## 1) Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2) Configure env

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set `DATABASE_URL` (required) and `UPDATER_SHARED_TOKEN` (optional but recommended).

## 3) Run locally

```powershell
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

```powershell
curl http://127.0.0.1:8000/health
```

Validation test:

```powershell
curl -X POST http://127.0.0.1:8000/updater/validate `
  -H "Content-Type: application/json" `
  -d '{"account_email":"testmail@gmail.com","device_id":"device-uuid-001","app_version":"1.0.0"}'
```

## 4) Deploy (Render)

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:$PORT`
- Env vars: `DATABASE_URL`, `UPDATER_SHARED_TOKEN`
