# College Management Backend

FastAPI backend for a College Management System. This project is the improved `APP` version of the earlier reference backend. It keeps core college-management functionality in `CMS_BASICS`, optional/extra functionality in `CMS_extras`, and shared infrastructure in `Utils`.

## What It Does

The backend provides APIs for:

- Authentication and user management
- Students, teachers, staff, admissions, courses, subjects
- Attendance, fees, marks, reports, dashboard summaries
- Meetings, participants, and meeting messages

After login, the backend also returns a role-specific `dashboard` payload so the frontend can render the first screen immediately without waiting for separate dashboard calls.

## Tech Stack

- Python 3.11+
- FastAPI
- Alembic
- Uvicorn
- SQLAlchemy ORM
- MySQL via PyMySQL
- Pydantic / pydantic-settings
- JWT authentication
- Passlib bcrypt password hashing

## Project Structure

```text
D:\CMS\Backend_prod
|-- MainApplication.py
|-- requirements.txt
|-- requirement.txt
|-- .env.example
|-- APP
|   |-- CMS_BASICS
|   |   |-- Admission
|   |   |-- Attendance
|   |   |-- Course
|   |   |-- Login_resister
|   |   |-- Marks
|   |   |-- Reports
|   |   |-- Staff
|   |   |-- Student
|   |   |-- Subject
|   |   |-- Teacher
|   |   |-- dashbordbyusers
|   |   `-- fees
|   |-- CMS_extras
|   |   |-- ChatBot
|   |   `-- Communication
|   |       |-- Meeting
|   |       `-- Messages
|   `-- Utils
|       |-- Config
|       `-- Database
`-- docs
```

## Setup

Create and activate a virtual environment if needed:

```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create a local `.env` file from `.env.example`:

```powershell
Copy-Item .env.example .env
```

Update the MySQL settings in `.env`:

```env
DB_URL=jdbc:mysql://localhost:3306/collegemanagement_system
DB_USERNAME=cms_app
DB_PASSWORD=your_mysql_password
```

Make sure the database exists:

```sql
CREATE DATABASE collegemanagement_system;
```

## Run

```powershell
.\.venv\Scripts\python.exe -m APP.Utils.Database.MigrationConfig status
.\.venv\Scripts\python.exe -m APP.Utils.Database.MigrationConfig upgrade head
.\.venv\Scripts\python.exe -m uvicorn MainApplication:app --host 0.0.0.0 --port 8000
```

The server listens on `0.0.0.0:8000`, which means it accepts connections on all network interfaces. In a browser, use:

- `http://localhost:8000/health/live`
- `http://localhost:8000/health/ready`
- `http://127.0.0.1:8000/health/live`

API docs:

- `http://localhost:8000/docs`
- `http://localhost:8000/redoc`

## Login And Dashboard

Login endpoint:

```http
POST /api/auth/login
```

Request:

```json
{
  "username": "admin",
  "password": "admin123"
}
```

Response includes auth data plus dashboard data:

```json
{
  "token": "...",
  "accessToken": "...",
  "refreshToken": "...",
  "tokenType": "Bearer",
  "issuedAt": "2026-04-22T...",
  "expiresAt": "2026-04-22T...",
  "userId": 1,
  "username": "admin",
  "email": "admin@college.com",
  "role": "Admin",
  "studentId": null,
  "dashboard": {
    "type": "admin",
    "summary": {}
  }
}
```

The dashboard payload depends on role:

- `Admin`: global college summary.
- `Staff`: staff profile plus global summary.
- `Student`: student profile, attendance stats, fee stats, recent attendance, recent fees, pending fees, recent marks.
- `Teacher`: teacher profile, assigned courses, assigned subjects, student counts by assigned course.

## Main API Groups

Most endpoints require a Bearer token from login.

```text
/api/auth
/api/users
/api/courses
/api/subjects
/api/students
/api/admissions
/api/attendance
/api/fees
/api/marks
/api/staff
/api/teachers
/api/dashboard
/api/reports
/api/meetings
```

New auth/session endpoints:

```text
POST /api/auth/login
POST /api/auth/refresh
POST /api/auth/logout
```

Paged list endpoints are available for large datasets without breaking the older list endpoints:

```text
/api/users/page
/api/students/page
/api/teachers/page
/api/attendance/page
/api/fees/page
/api/marks/page
```

See [docs/API_OVERVIEW.md](docs/API_OVERVIEW.md) for the endpoint list.

## Important Design Notes

The project uses a layered pattern:

```text
Controller -> Service -> Repository -> SQLAlchemy Model -> Database
       DTO/schema objects carry request and response data
```

This keeps HTTP routing, business logic, and database access separate. That makes modules easier to test, modify, and reason about.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full explanation.

## Configuration

Configuration is read from `.env` by `APP/Utils/Config/AppConfig.py`.

Important variables:

```env
APP_ENV=development
SERVER_PORT=8000
DB_URL=jdbc:mysql://localhost:3306/collegemanagement_system
DB_USERNAME=cms_app
DB_PASSWORD=your_mysql_password
JWT_SECRET=change-this-secret-key-change-this-secret-key
REFRESH_TOKEN_EXPIRATION_DAYS=14
MAX_ACTIVE_REFRESH_TOKENS_PER_USER=5
LOGIN_RATE_LIMIT_WINDOW_SECONDS=300
LOGIN_RATE_LIMIT_MAX_ATTEMPTS=5
LOGIN_RATE_LIMIT_LOCKOUT_SECONDS=900
CORS_ALLOWED_ORIGIN_PATTERNS=http://localhost:3000,http://127.0.0.1:3000
RUN_MIGRATIONS_ON_STARTUP=false
AUTO_INITIALIZE_SCHEMA=false
BOOTSTRAP_ADMIN_ENABLED=false
BOOTSTRAP_SAMPLE_DATA_ENABLED=false
```

Do not commit `.env`. It contains secrets. Use `.env.example` as the shared template.

## Production Notes

- Database schema changes are now migration-driven with Alembic.
- Normal API startup no longer creates or mutates schema automatically.
- Production should use `APP_ENV=production`, a non-default `JWT_SECRET`, explicit `CORS_ALLOWED_ORIGIN_PATTERNS`, explicit `TRUSTED_HOSTS`, and a dedicated DB user instead of `root`.
- Login now uses short-lived access tokens plus revocable refresh tokens.
- Repeated failed logins are rate-limited and temporarily locked out.
- Student, teacher, dashboard, report, attendance, fee, and mark routes now enforce role-scoped access instead of only “any logged-in user”.
- Seed data and bootstrap admin creation should stay disabled in production.
- Existing databases that predate Alembic should be baselined with `python -m APP.Utils.Database.MigrationConfig stamp 20260511_01` before running later migrations.
- See [docs/PRODUCTION_DEPLOYMENT.md](docs/PRODUCTION_DEPLOYMENT.md) for the deployment checklist.

## Verification Commands

Syntax check:

```powershell
python -B -m py_compile MainApplication.py
```

Import check:

```powershell
.\.venv\Scripts\python.exe -B -c "import MainApplication; print(MainApplication.app.title)"
```

Health check after server starts:

```powershell
Invoke-RestMethod http://localhost:8000/health/live
Invoke-RestMethod http://localhost:8000/health/ready
```

## More Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Overview](docs/API_OVERVIEW.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Production Deployment](docs/PRODUCTION_DEPLOYMENT.md)
- [Ubuntu Server Setup](docs/UBUNTU_SERVER_SETUP.md)
- [System Requirements](docs/SYSTEM_REQUIREMENTS.md)
