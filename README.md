# CCTV-Forensics

AI-powered CCTV video forensics: tamper-evident evidence storage, chain of custody,
and detection of possible video manipulation. Final-year project.

## Status

Initial setup in progress: backend skeleton (health endpoints, settings, JSON logging,
tests), a PostgreSQL database in Docker with append-only custody tables, and a React
frontend with a status page.

## Requirements

- Python 3.13
- [uv](https://docs.astral.sh/uv/)
- Docker Desktop
- Node.js 20.19+ (or 22.12+) and npm, for the frontend

## Install the packages

Backend:

```
cd backend
uv sync
```

The package list is in `backend/pyproject.toml`.

Frontend:

```
cd frontend
npm install
```

The package list is in `frontend/package.json`.

## Start the database

```
copy .env.example .env
docker compose up -d
cd backend
uv run alembic upgrade head
```

Open `.env` first and set your own `POSTGRES_PASSWORD` and `APP_DB_PASSWORD`
(letters and digits only, and different from each other).
The database listens on `127.0.0.1:5433`.

## Run the backend

```
cd backend
uv run uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to see the API.

## Run the frontend

The frontend calls the API, so start the backend first.

```
cd frontend
npm run dev
```

Open http://localhost:5173/. The page shows three status lights (API, database, version).
In development, Vite forwards every `/api` request to the backend on port 8000,
so no CORS setup is needed.

## Endpoints so far

| Method | Path | Meaning |
|---|---|---|
| GET | `/api/v1/health` | the process is running |
| GET | `/api/v1/ready` | the process can reach its database |
| GET | `/api/v1/version` | which version is running |

Every response carries an `X-Request-ID` header, and every log line is JSON.

## Run the tests

```
cd backend
uv run pytest
```

The database tests need the database running (`docker compose up -d`).
Without it they are skipped, not failed.

## Check code quality

Backend (inside `backend/`):

```
uv run ruff format .
uv run ruff check .
uv run mypy app tests
uv run pytest
```

Frontend (inside `frontend/`):

```
npm run lint
npm run build
```

## Documentation

- [docs/srs.md](docs/srs.md): software requirements specification
- [CONTRIBUTING.md](CONTRIBUTING.md): how we work as a team