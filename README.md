# CCTV-Forensics

![CI](https://github.com/hema-chandiran07/CCTV-Forensics/actions/workflows/ci.yml/badge.svg)

AI-powered CCTV video forensics: tamper-evident evidence storage, chain of custody,
and detection of possible video manipulation. Final-year project.

## Status

Initial setup in progress: backend skeleton (health endpoints, settings, JSON logging,
tests), a PostgreSQL database with append-only custody tables, a React frontend with
a status page, Docker images so the whole system starts with one command, and
automatic code checks (pre-commit hooks and GitHub Actions).

## Requirements

- Docker Desktop
- Git

To develop (not needed just to run it):

- Python 3.13 and [uv](https://docs.astral.sh/uv/)
- Node.js 20.19+ (or 22.12+) and npm

## Quick start: run everything in Docker

```
git clone https://github.com/hema-chandiran07/CCTV-Forensics.git
cd CCTV-Forensics
copy .env.example .env
```

(On macOS or Linux use `cp` instead of `copy`.)

Open `.env` and set your own `POSTGRES_PASSWORD` and `APP_DB_PASSWORD`
(letters and digits only, and different from each other). Then:

```
docker compose up -d --build
```

| What | Address |
|---|---|
| Web app (status page) | http://localhost:8080 |
| API docs | http://localhost:8000/docs |
| Database (for pgAdmin or psql) | 127.0.0.1:5433 |

Startup order: database, then a one-time migration job, then the API, then the web app.
All ports are published to your own machine only.

Useful commands:

```
docker compose ps -a          # what is running
docker compose logs -f api    # follow the API log
docker compose up -d --build  # rebuild after changing code
docker compose down           # stop and remove containers (your data is kept)
```

`docker compose down -v` also deletes the database. Use it only to start from scratch.

## Development mode

Run only the database in Docker, and the API and frontend on your own machine.
First stop the containers that use the same ports:

```
docker compose stop api web
docker compose up -d db
```

Install the packages:

```
cd backend
uv sync
cd ../frontend
npm install
```

Turn on the commit checks (once per clone):

```
cd ../backend
uv run pre-commit install --hook-type pre-commit --hook-type pre-push
```

Create the tables:

```
uv run alembic upgrade head
```

Run the backend:

```
uv run uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to see the API.

Run the frontend (in a second terminal; it needs the backend running):

```
cd frontend
npm run dev
```

Open http://localhost:5173/. In development, Vite forwards every `/api` request to
the backend on port 8000, so no CORS setup is needed.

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

The database tests need the database running (`docker compose up -d db`).
Without it they are skipped, not failed.

## Check code quality

Formatting, linting and secret checks run **automatically on every `git commit`**
(pre-commit hooks), and type checks run on `git push`. GitHub also runs every check on
each push and pull request (see the CI badge above).

To run the backend checks by hand (inside `backend/`):

```
uv run ruff format .
uv run ruff check .
uv run mypy app tests
uv run pytest
```

To run the frontend checks by hand (inside `frontend/`):

```
npm run lint
npm run build
```

## Documentation

- [docs/srs.md](docs/srs.md): software requirements specification
- [CONTRIBUTING.md](CONTRIBUTING.md): how we work as a team
