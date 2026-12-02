# Harbor & Pine customer support

Polls a demo Gmail inbox, saves every email in Supabase, and answers from a knowledge base. Python makes the final decision. The dashboard is served by FastAPI and opened through an SSH tunnel.

## Fill in before you run it

Copy `.env.example` to `.env` and set:

1. Gmail OAuth. Create a demo Gmail account and a Google Cloud desktop client with the `gmail.modify` scope. Put `credentials.json` in the project root, then run `uv run python scripts/get_refresh_token.py` and copy the three printed values into `.env`.
2. `DATABASE_URL`. Create a Supabase project, run `supabase db push` for `supabase/migrations/20261028100000_create_tables.sql`, and use the session pooler string on port 5432.
3. `ANTHROPIC_API_KEY`.
4. `DASHBOARD_PASSWORD`.

Seed the knowledge base with `uv run python -m scripts.seed_knowledge_base`.

## Run locally

```
uv run fastapi dev app/main.py
uv run watchfiles "python -m app.poller" app .env
cd dashboard && npm run dev
```

Open the Vite URL and log in with `DASHBOARD_USERNAME` and `DASHBOARD_PASSWORD`. Health check: `http://127.0.0.1:8000/health`.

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
