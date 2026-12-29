# Contributing

## First-time setup

1. Install Python 3.13, uv, Git, Docker Desktop, and Node.js 20.19+ (or 22.12+).
2. Clone and install:

```
git clone https://github.com/hema-chandiran07/CCTV-Forensics.git
cd CCTV-Forensics
copy .env.example .env
```

3. Open `.env` and set your own `POSTGRES_PASSWORD` and `APP_DB_PASSWORD`
   (letters and digits only, and different from each other).
4. Start the database and install both sides:

```
docker compose up -d
cd backend
uv sync
uv run alembic upgrade head
uv run pytest
cd ../frontend
npm install
```

If `pytest` shows `31 passed`, you are ready. If it shows `skipped`, the database
is not running: check `docker compose ps`.

## Branches

- Never commit directly to `main`.
- One branch per task. Name it `feature/<module>-<topic>`, for example
  `feature/m1-upload`. For bug fixes use `fix/<topic>`.

```
git switch main
git pull
git switch -c feature/m1-upload
```

## Commit messages

Format: `type(scope): short description` (no space before the colon).

| Type | Use for |
|---|---|
| feat | new functionality |
| fix | bug fix |
| test | adding or changing tests |
| docs | documentation only |
| build | dependencies and tooling |
| chore | housekeeping |
| refactor | restructuring without changing behaviour |

Example: `feat(api): add evidence upload endpoint`

Make small commits, one idea each.

## Before you push

Backend, in `backend/`. All four must pass:

```
uv run ruff format .
uv run ruff check .
uv run mypy app tests
uv run pytest
```

If you changed the frontend, also run these in `frontend/`:

```
npm run lint
npm run build
```

## Pull requests

1. Push your branch: `git push -u origin feature/m1-upload`
2. Open a pull request into `main` on GitHub.
3. The other person reviews it. Merge only when the review is done and checks pass.
4. Delete the branch after merging, then `git switch main` and `git pull`.

## Adding a Python package

```
uv add <package>          # normal library
uv add --dev <package>    # development tool
```

Then add a short `#` comment after it in `backend/pyproject.toml`.
Commit `pyproject.toml` and `uv.lock` together.

## Adding a frontend package

```
cd frontend
npm install <package>             # normal library
npm install --save-dev <package>  # development tool
```

Commit `package.json` and `package-lock.json` together.

## Never commit

- `.env` files, passwords, keys
- video files, datasets, model weights
- the `.venv` and `node_modules` folders

`.gitignore` blocks most of these, but check `git status` before every commit.