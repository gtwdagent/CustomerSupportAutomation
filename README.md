# Harbor & Pine customer support

Polls a demo Gmail inbox, saves every email in Supabase, and answers from a knowledge base. Python makes the final decision. The dashboard is served by FastAPI and opened through an SSH tunnel.

## Fill in before you run it

Copy `.env.example` to `.env` and set:

1. Gmail OAuth. Create a Google Cloud **Web application** OAuth client with the `gmail.modify` scope and register `https://gettheworkdone.in/` as an authorized redirect URI. Set `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI` in `.env`.
2. Generate an encryption key for the OAuth refresh token and set `GOOGLE_TOKEN_ENCRYPTION_KEY` in `.env`:

   ```
   uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   Keep this key stable and private; changing it makes the stored token unreadable.
3. `DATABASE_URL`. Create a Supabase project, apply all migrations with `supabase db push`, and use the Supabase session pooler connection string on port 5432. Copy the URL into `.env` (not `.env.example`); percent-encode reserved characters in the username or password (for example, `@` as `%40` and `#` as `%23`). `?sslmode=require&connect_timeout=10` may be added to the URL if it is not already present. Optionally set `GOOGLE_REFRESH_TOKEN` as a Gmail fallback for temporary database outages; the database-stored encrypted token still takes precedence when the database is available.
4. `DEEPSEEK_API_KEY`.
5. `DASHBOARD_PASSWORD`.

Seed the knowledge base with `uv run python -m scripts.seed_knowledge_base`.

## Run locally

```
uv run fastapi dev app/main.py
uv run watchfiles "uv run python -m app.poller" app .env
cd dashboard && npm run dev
```

Open the Vite URL and log in with `DASHBOARD_USERNAME` and `DASHBOARD_PASSWORD`. Health check: `http://127.0.0.1:8000/health`.
After deploying behind `https://gettheworkdone.in`, sign in to the dashboard and visit `https://gettheworkdone.in/auth/google` to connect Gmail. The refresh token is encrypted before it is stored in Postgres.
You can open the same web authorization flow from a terminal with `uv run python scripts/get_refresh_token.py`. The app must be deployed and reachable, and the browser will prompt you to sign in to the dashboard if needed.

Try one decision without sending mail:

```
uv run python playground/try_pipeline.py
```

Run the 18 golden emails:

```
uv run python -m evals.run_evals
```

## Deploy

The API listens on `127.0.0.1:8080` only. SSH to the VPS as a non-root user, with password and root logins off, and a firewall that allows port 22 from your IP only. Then:

```
docker compose up -d --build
ssh -L 8080:localhost:8080 support-vps
```

Open `http://localhost:8080` while the tunnel is open. Set `POLL_INTERVAL_SECONDS=600` on the server.
