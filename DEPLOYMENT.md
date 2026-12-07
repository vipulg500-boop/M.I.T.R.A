# MITRA — Production Deployment Guide

## 1. Project Overview

MITRA (Multipurpose Information & Technical Resource
Assistant) is a smart campus application developed
for BMSIT.

## 2. Deployment Architecture

Frontend: Netlify
Backend: Render (FastAPI)
Database: Neon PostgreSQL
Python: 3.11
Repository: GitHub

## 3. Deployment Branch

feat/cloud-deployment

## 4. Local Backend Setup

Navigate to the backend directory.

```bash
python -m venv .venv
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a .env file using .env.example as reference.
Configure the required environment variables.

Start the application:

```bash
python -m uvicorn main:app --port 8001
```

API documentation:

http://127.0.0.1:8001/docs

## 5. Production Environment Variables

DATABASE_URL=<Neon PostgreSQL connection string>
SECRET_KEY=<secure JWT signing key>
SMART_DOCS_ADMIN_KEY=<secure administrative key>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
APP_ENV=production
FRONTEND_URL=<Netlify frontend URL>
PYTHON_VERSION=3.11.11

Never commit actual environment variable values.

## 6. Render Backend Configuration

Service Type: Web Service
Runtime: Python
Root Directory: backend
Branch: feat/cloud-deployment

Build Command:

pip install -r requirements.txt

Start Command:

python -m uvicorn main:app --host 0.0.0.0 --port $PORT

Health Check Path:

/health

## 7. Netlify Frontend Configuration

Update the API constant in frontend/index.html
to the deployed Render backend URL.

Upload the frontend directory through Netlify's
manual deployment interface.

Set FRONTEND_URL on Render to the exact
Netlify HTTPS origin.

## 8. Database Configuration

Provider: Neon PostgreSQL
Project: mitra-production
Branch: production
Region: Singapore

The backend initializes missing database tables
automatically during application startup.

Do not rerun seed.sql on an existing database
without reviewing its contents.

## 9. Security

- Environment files must remain excluded from Git.
- Production requires PostgreSQL.
- Administrative endpoints require X-Admin-Key.
- Student authentication uses JWT.
- CORS permits explicitly configured origins.
- Previously exposed credentials must be rotated.
- Administrative keys must never be embedded
  in frontend JavaScript.

## 10. Deployment Validation

Completed local validation:

- PostgreSQL connectivity
- Student registration and login
- JWT authentication
- Core academic API endpoints
- Frontend-backend integration
- Linux dependency installation
- Linux backend startup
- Document processing library imports
- Unauthorized administrative access rejection

Observed baseline Linux memory usage: 159.5 MiB.

Pending production validation:

- Hosted API connectivity
- Production CORS
- Authorized administrative operations
- OCR peak memory consumption
- Test-data and credential review
- End-to-end production acceptance testing

## 11. Troubleshooting

HTTP 401:
Check student authentication.

HTTP 403:
Check administrative authorization.

HTTP 503:
Check administrative key configuration.

Database connection failure:
Verify DATABASE_URL and Neon connectivity.

Frontend connection failure:
Verify the API URL and CORS configuration.

Memory-related failures:
Review hosting limits and OCR resource consumption.

## 12. Rollback

Redeploy the last verified backend commit on Render.

Restore the previous frontend deployment on Netlify.

Database rollback must be handled separately.
Do not delete or reseed production data as part
of an application rollback.

## 13. Production URLs

Frontend: https://luxury-griffin-e4f73e.netlify.app
Backend: https://mitra-backend-1n1h.onrender.com
API Documentation: https://mitra-backend-1n1h.onrender.com/docs

Deployment Status: Successfully deployed
Deployment Date: 7 December 2026