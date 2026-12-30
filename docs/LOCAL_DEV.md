# Local development

## Requirements

- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 for the backend)
- Node.js 24 and npm
- PostgreSQL 16 or newer (CI uses 18)

## 1. Database

```bash
createdb automl
```

The backend connects to `postgresql+psycopg://localhost:5432/automl` as your OS user by default. To use another URL, set `AUTOML_DATABASE_URL` in `backend/.env`.

## 2. Backend

```bash
cd backend
cp .env.example .env          # optional; every setting has a default
uv sync
uv run alembic upgrade head   # create the tables
uv run uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs · health check: http://localhost:8000/health

## 3. Frontend

```bash
cd frontend
cp .env.example .env.local    # optional; defaults to http://localhost:8000
npm install
npm run dev
```

App: http://localhost:3000

## Checks (the same ones CI runs)

```bash
# backend
cd backend
uv run ruff check . && uv run ruff format --check .
uv run alembic check
uv run pytest

# frontend
cd frontend
npm run lint && npm run typecheck && npm test && npm run build
```

Database tests create and drop their own throwaway databases. Without PostgreSQL they are skipped locally; CI sets `AUTOML_REQUIRE_DATABASE=1` so they fail there instead.

## Troubleshooting

- **The frontend says "API offline":** start the backend, and check that `NEXT_PUBLIC_API_URL` points at it.
- **CORS errors in the browser:** add the frontend's origin to `AUTOML_CORS_ORIGINS` in `backend/.env`.
- **`relation "datasets" does not exist`:** run `uv run alembic upgrade head`.
- **Readable logs:** set `AUTOML_LOG_FORMAT=console`.
