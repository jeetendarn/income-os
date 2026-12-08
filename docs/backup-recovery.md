# Backup & Recovery
Free Supabase plans have NO automatic downloadable backups and pause inactive projects. Back up manually.

## Backup (do weekly)
1. In the app: Settings -> Export CSV and Export JSON. Store copies outside Supabase (cloud drive).
2. Full DB dump (needs Postgres client tools + the connection string):
   `pg_dump "$DATABASE_URL" --no-owner --format=custom -f backup-YYYYMMDD.dump`
   (Or `supabase db dump -f backup.sql` with the Supabase CLI, after `supabase login` and `supabase link`.)

## Restore
- Full: create a new Supabase project, run `database/schema.sql`, then
  `pg_restore --data-only --no-owner -d "$NEW_DATABASE_URL" backup.dump`
- From exports: re-create sources, then re-import rows from JSON via the API (POST /api/transactions).

## Verify
After restore compare: `select count(*), sum(amount) from transactions;` against the original / the exported file.

STATUS: These procedures are documented but have NOT been executed by me against a real Supabase project. Run one restore drill into a scratch project before trusting them.
