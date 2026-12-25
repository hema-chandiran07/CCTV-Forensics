# CCTV-Forensics

AI-powered CCTV video forensics: tamper-evident evidence storage, chain of custody,
and detection of possible video manipulation. Final-year project.

## Status

Initial setup done: backend skeleton with a health endpoint and one passing test.

## Requirements

- Python 3.13
- [uv](https://docs.astral.sh/uv/)

## Run the backend

```
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs to see the API.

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