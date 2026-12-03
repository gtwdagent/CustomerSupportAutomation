create table google_oauth_tokens (
  id smallint primary key check (id = 1),
  encrypted_refresh_token text not null,
  updated_at timestamptz not null default now()
);

alter table google_oauth_tokens enable row level security;
