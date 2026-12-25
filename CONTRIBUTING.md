# Contributing

## First-time setup

1. Install Python 3.13, uv and Git.
2. Clone and install:

```
git clone https://github.com/hema-chandiran07/CCTV-Forensics.git
cd CCTV-Forensics/backend
uv sync
uv run pytest
```

If `pytest` shows `passed`, you are ready.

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

Run these in `backend/`. All four must pass:

```
uv run ruff format .
uv run ruff check .
uv run mypy app tests
uv run pytest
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

## Never commit

- `.env` files, passwords, keys
- video files, datasets, model weights
- the `.venv` folder

`.gitignore` blocks most of these, but check `git status` before every commit.