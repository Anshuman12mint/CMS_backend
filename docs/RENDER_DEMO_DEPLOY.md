# Render Demo Deploy

This guide is for a simple college demo deployment on Render's free web service.

## What this setup does

- deploys the backend as a Render Web Service
- uses SQLite instead of your local MySQL database
- auto-creates the schema at startup
- auto-creates an admin user
- loads demo sample data at startup

This is good for a demo because it comes up ready even after Render restarts the free service.

## Important limitation

Render free services use ephemeral local storage and can spin down after inactivity. For this demo setup, that means your sample/demo data may reset, which is acceptable for classroom presentation use.

## Before you start

Render deploys from GitHub, GitLab, or Bitbucket. Your current `Backend_prod` folder must be pushed to a repo first.

If you use the larger `CMS` repository, set the Render **Root Directory** to:

```text
Backend_prod
```

If you create a dedicated repo just for the backend, push the contents of `Backend_prod` there and you do not need a root directory override.

## Recommended manual settings in Render

From the Render dashboard:

1. Click **New Web Service**
2. Connect your GitHub repo
3. Pick the repo that contains `Backend_prod`
4. If needed, set **Root Directory** to `Backend_prod`
5. Use these values:

```text
Name: cms-backend-demo
Language: Python 3
Branch: main
Region: Singapore
Build Command: pip install -r requirements.txt
Start Command: uvicorn MainApplication:app --host 0.0.0.0 --port $PORT
```

6. Choose the **Free** plan
7. Set **Health Check Path** to:

```text
/health/ready
```

## Environment variables to add in Render

```env
PYTHON_VERSION=3.11.11
APP_ENV=staging
LOG_LEVEL=INFO
DOCS_ENABLED=true
TRUSTED_HOSTS=*
DB_URL=sqlite+pysqlite:///./demo.db
DB_USERNAME=
DB_PASSWORD=
AUTO_INITIALIZE_SCHEMA=true
RUN_MIGRATIONS_ON_STARTUP=false
BOOTSTRAP_ADMIN_ENABLED=true
BOOTSTRAP_ADMIN_USERNAME=admin
BOOTSTRAP_ADMIN_PASSWORD=admin12345
BOOTSTRAP_ADMIN_EMAIL=admin@example.com
BOOTSTRAP_SAMPLE_DATA_ENABLED=true
JWT_SECRET=change-this-before-sharing-the-link
CORS_ALLOWED_ORIGIN_PATTERNS=*
```

## Demo logins

If sample data loads successfully, these accounts should work:

```text
Admin
username: admin
password: admin12345
```

```text
Teacher
username: rajesh
password: teacher123
```

```text
Student
username: rohit
password: student123
```

```text
Student
username: anjali
password: student123
```

## After deploy

Once Render finishes building:

- open `/health/live`
- open `/health/ready`
- open `/docs`
- test `/api/auth/login`

Example:

```text
https://your-service-name.onrender.com/health/live
https://your-service-name.onrender.com/docs
```

## Best demo tip

Open the Render URL 1 to 2 minutes before your college presentation so the free service wakes up and avoids the cold-start wait in front of the class.
