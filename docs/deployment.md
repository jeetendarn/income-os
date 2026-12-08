# Deployment
1. Supabase: create project; SQL editor -> run `database/schema.sql`. Settings -> API: copy URL, anon key, JWT secret. Settings -> Database: copy the pooler connection string (use `postgresql+psycopg://...`).
2. Render: New Web Service from GitHub repo (uses render.yaml). Set DATABASE_URL, SUPABASE_JWT_SECRET, CORS_ORIGINS=https://YOUR-APP.vercel.app. Health check: /health. Free tier sleeps after inactivity (first request is slow).
3. Vercel: import repo, root `frontend`, build `npm run build`, output `dist`. Env: VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY, VITE_API_URL=<render URL>.
4. Supabase Auth -> URL config: add your Vercel URL as Site URL.
Never commit .env files. Never put the service-role key in the frontend.
