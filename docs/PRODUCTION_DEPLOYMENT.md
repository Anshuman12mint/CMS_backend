# Production Deployment

## 1. Prepare Environment

- Copy `.env.production.example` to `.env`.
- Set `APP_ENV=production`.
- Set a real `JWT_SECRET`.
- Set `CORS_ALLOWED_ORIGIN_PATTERNS` to your frontend origin.
- Set `TRUSTED_HOSTS` to your API domain.
- Use a dedicated MySQL application user instead of `root`.
- Keep `BOOTSTRAP_ADMIN_ENABLED=false`.
- Keep `BOOTSTRAP_SAMPLE_DATA_ENABLED=false`.
- Keep `AUTO_INITIALIZE_SCHEMA=false`.
- Keep `DOCS_ENABLED=false` unless you explicitly want docs exposed.

## 2. Run Migrations

If this is an existing database that already contains the CMS schema but does not have an `alembic_version` table yet, baseline it first:

```powershell
.\.venv\Scripts\python.exe -m APP.Utils.Database.MigrationConfig stamp 20260511_01
```

Then run the current migrations:

```powershell
.\.venv\Scripts\python.exe -m APP.Utils.Database.MigrationConfig upgrade head
```

## 3. Start The API

```powershell
.\.venv\Scripts\python.exe -m uvicorn MainApplication:app --host 0.0.0.0 --port 8000 --workers 2
```

## 4. Verify

- `GET /health/live`
- `GET /health/ready`
- `POST /api/auth/login`

## 5. Operational Notes

- Run the API behind HTTPS at a reverse proxy.
- Rotate `JWT_SECRET` through environment management, not source control.
- Back up the database and monitor failed logins, 429 lockouts, and 5xx errors.
- Refresh tokens are stored server-side and can be revoked through logout.
- Apply future schema changes with Alembic before or during deployment.
