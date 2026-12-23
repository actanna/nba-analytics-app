# NBA Analytics

A web app for comparing NBA players on current-season offense, defense and accolades.

**Status:** early setup. The starter page runs; the player table and comparisons are not built yet.

## Setup

Requires Python 3.10 or newer.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt

## Run

Press F5 in VS Code, or:

    flask --app app run --debug --port 5001

Then open http://127.0.0.1:5001. (Port 5000 is avoided because macOS AirPlay uses it.)

## Check your code

CI runs these same checks:

    ruff check .
    ruff format --check .
    pytest

## Branches

| Branch | Purpose |
|--------|---------|
| `dev`  | Day-to-day work. Push here first. |
| `main` | Stable code. Changes arrive by pull request from `dev`. |

1. Commit on `dev` and run `git push`. CI runs the checks.
2. When they pass, open a pull request from `dev` into `main` on GitHub.
3. CI runs again and confirms the pull request comes from `dev`.
4. Merge with **Create a merge commit** (squashing makes `dev` and `main` drift apart). Keep the `dev` branch.

## Project layout

    app/
      __init__.py     creates the Flask app
      routes.py       page URLs
      templates/      HTML
      static/         CSS and JavaScript
    tests/            pytest tests
    .github/          CI workflow and pull request template
