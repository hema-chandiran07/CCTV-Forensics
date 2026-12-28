# CCTV-Forensics

AI-powered CCTV video forensics: tamper-evident evidence storage, chain of custody,
and detection of possible video manipulation. Final-year project.

## Status

Initial setup in progress: backend skeleton with a health endpoint, settings,
tests, and a PostgreSQL database in Docker.

## Requirements

- Python 3.13
- [uv](https://docs.astral.sh/uv/)
- Docker Desktop

## Install the Python packages

```
cd backend
uv sync
```

The package list is in `backend/pyproject.toml`.

## Start the database

```
copy .env.example .env
docker compose up -d
cd backend
uv run alembic upgrade head
```

Open `.env` first and set your own `POSTGRES_PASSWORD` and `APP_DB_PASSWORD`
(letters and digits only, and different from each other).
The database listens on `localhost:5433`.

## Run the backend

```
cd backend
uv run uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to see the API.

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

## Check code quality

```
cd backend
uv run ruff format .
uv run ruff check .
uv run mypy app tests
uv run pytest
```

## Documentation

- [docs/srs.md](docs/srs.md): software requirements specification
- [CONTRIBUTING.md](CONTRIBUTING.md): how we work as a team