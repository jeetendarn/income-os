-- INCOME OS schema. Run in Supabase SQL editor (or via Supabase CLI migration).
create extension if not exists pgcrypto;

create table if not exists profiles (
  id uuid primary key references auth.users(id) on delete restrict,
  email text not null,
  display_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists income_sources (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete restrict,
  name text not null check (length(trim(name)) > 0),
  description text,
  is_active boolean not null default true,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (id, user_id),
  unique (user_id, name)
);

create table if not exists transactions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null,
  income_source_id uuid not null,
  amount numeric(14,2) not null check (amount > 0),
  transaction_date date not null,
  description text not null,
  notes text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  -- ownership constraint: a transaction can only reference its owner's source
  foreign key (income_source_id, user_id)
    references income_sources (id, user_id) on delete restrict
);

create table if not exists backup_history (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references profiles(id) on delete restrict,
  backup_type text not null check (backup_type in ('csv','json','xlsx','database')),
  backup_timestamp timestamptz not null default now(),
  backup_status text not null check (backup_status in ('success','failed'))
);

create index if not exists idx_tx_user_date on transactions (user_id, transaction_date desc);
create index if not exists idx_tx_user_source on transactions (user_id, income_source_id);
create index if not exists idx_src_user on income_sources (user_id);
create index if not exists idx_backup_user on backup_history (user_id, backup_timestamp desc);

create or replace function set_updated_at() returns trigger as $$
begin new.updated_at = now(); return new; end; $$ language plpgsql;

create trigger trg_profiles_upd before update on profiles for each row execute function set_updated_at();
create trigger trg_sources_upd before update on income_sources for each row execute function set_updated_at();
create trigger trg_tx_upd before update on transactions for each row execute function set_updated_at();

-- Row Level Security
alter table profiles enable row level security;
alter table income_sources enable row level security;
alter table transactions enable row level security;
alter table backup_history enable row level security;

create policy profiles_own on profiles for all using (id = auth.uid()) with check (id = auth.uid());
create policy sources_own on income_sources for all using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy tx_own on transactions for all using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy backup_own on backup_history for all using (user_id = auth.uid()) with check (user_id = auth.uid());

-- Auto-create profile on signup
create or replace function handle_new_user() returns trigger as $$
begin
  insert into profiles (id, email) values (new.id, new.email) on conflict do nothing;
  return new;
end; $$ language plpgsql security definer set search_path = public;
create trigger on_auth_user_created after insert on auth.users for each row execute function handle_new_user();
