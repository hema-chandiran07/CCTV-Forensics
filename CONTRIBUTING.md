# Contributing

## First-time setup

1. Install Git, Docker Desktop, Python 3.13 with uv, and Node.js 20.19+ (or 22.12+).
2. Clone and configure:

```
git clone https://github.com/hema-chandiran07/CCTV-Forensics.git
cd CCTV-Forensics
copy .env.example .env
```

3. Open `.env` and set your own `POSTGRES_PASSWORD` and `APP_DB_PASSWORD`
   (letters and digits only, and different from each other).
4. Check that the whole system starts:

```
docker compose up -d --build
```

Open http://localhost:8080. All three status lights should be green.

5. Switch to development mode, turn on the commit checks, and run the tests:

```
docker compose stop api web
cd backend
uv sync
uv run pre-commit install --hook-type pre-commit --hook-type pre-push
uv run pytest
cd ../frontend
npm install
```

If `pytest` shows `31 passed`, you are ready. If it shows `skipped`, the database
is not running: check `docker compose ps`. See the README for how to run the
backend and frontend while developing.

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

## Commit checks (pre-commit)

When you run `git commit`, hooks check your staged files: trailing spaces, final newline,
valid YAML, large files, private keys, and `ruff` formatting and linting.
Before `git push`, `mypy` runs as well.

If a hook says `Failed` and `files were modified by this hook`, it fixed the files
for you. Stage them again and repeat the same commit:

```
git add <the files>
git commit -m "same message as before"
```

If a hook fails without modifying anything, read its message and fix the problem.
Do not skip the hooks with `--no-verify`.

## Before you push

The hooks cover formatting, linting and type checks. Run the tests yourself
(the database must be running), in `backend/`:

```
uv run pytest
```

If you changed the frontend, also run these in `frontend/`:

```
npm run lint
npm run build
```

To run every backend check by hand:

```
uv run ruff format .
uv run ruff check .
uv run mypy app tests
uv run pytest
```

## Pull requests

1. Push your branch: `git push -u origin feature/m1-upload`
2. Open a pull request into `main` on GitHub.
3. Wait for the CI checks on the pull request to turn green. If one is red, open
   "Details" to read the log and fix it. The other person reviews it. Merge only
   when the review is done and CI is green.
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
