# INCOME OS
FastAPI + SQLAlchemy backend, React/TypeScript/Vite/Recharts frontend, Postgres (SQLite locally, hosted Postgres for deployment).

## Local setup
1. Run `database/schema.sql` in your Supabase project.
2. Backend: `cd backend && python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt`, copy `.env.example` to `.env`, fill it, then `uvicorn app.main:app --reload`. Tests: `pytest`.
3. Frontend: `cd frontend && npm install`, copy `.env.example` to `.env`, then `npm run dev`.

## Status (honest)
- Backend: 11 automated tests pass (SQLite in-memory; auth, CRUD, isolation, analytics, export).
- NOT yet verified: frontend build/tests, real Supabase connection, persistence/restart drill, backup restore, deployment.
- Not built: Alembic migrations (use schema.sql), Excel .xlsx (CSV opens in Excel), React Router/Tailwind/Zod, frontend tests, dedicated Monthly/Yearly/Source Analysis pages (analytics are on the Dashboard), theme switch, profile editing.
- Average monthly earnings INCLUDES zero-income months. The API connects as the DB owner, so ownership is enforced in code (every query filters by user_id); RLS protects direct Supabase access.
- Auth verifies HS256 JWTs; if your Supabase project uses asymmetric signing keys, JWKS verification is needed.

## Update: simple single-user login
Login is built in (default `abc@abc` / `abc`, set via APP_LOGIN_EMAIL / APP_LOGIN_PASSWORD). Locally data is stored in `backend/incomeos.db` (SQLite file; back it up by copying it). CHANGE the login and JWT_SECRET before hosting, and use hosted Postgres (DATABASE_URL) there, because Render's free disk is wiped on redeploy.


