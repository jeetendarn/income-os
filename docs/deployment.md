# Deployment (one link): Render + Neon Postgres
1. Neon (neon.tech, free): create project -> copy the connection string (postgresql://...). This is where your data lives permanently.
2. Push this repo to GitHub.
3. Render: New -> Blueprint -> pick the repo. Set DATABASE_URL (Neon string), APP_LOGIN_EMAIL, APP_LOGIN_PASSWORD. JWT_SECRET is auto-generated.
4. Open the https://income-os-XXXX.onrender.com link. Tables are created automatically on first start; redeploys never drop data.
Free-tier notes: Render sleeps after ~15 min idle (first load ~30-60s). Neon free keeps data but has size limits; export CSV/JSON regularly (Settings page).
