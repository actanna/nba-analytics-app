# NBA Analytics

A web app for comparing NBA players on current-season offense, defense and accolades.

**Status:** the player table (sort, search, filter) and side-by-side comparison of 2 to 4 players work,
with advanced stats and 0-100 scores.

## Setup

Requires Python 3.10 or newer.

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt

## Run

Press F5 in VS Code, or:

    flask --app app run --debug --port 5001

Then open http://127.0.0.1:5001. (Port 5000 is avoided because macOS AirPlay uses it.)

## Data

- **ESPN** (`app/espn.py`): basic stats and accolades. The API is public but undocumented, so it could
  change without notice.
- **pbpstats.com** (`app/pbpstats.py`): usage, rebound rates, and team results with each player on and
  off the floor. Players are matched to ESPN by name.

Responses are saved in `data/` (not committed): stats for an hour, accolades for a day. Delete the
folder to force a refresh. If a source is down, the app shows the last saved stats with a notice.

## Scores

Players get overall, offense and defense scores from 0 to 100. An average rotation player scores 50.

1. **Box score:** each stat is turned into points per 100 possessions with the published weights of
   [Box Plus/Minus 2.0](https://www.basketball-reference.com/about/bpm2.html), and each team's players
   are shifted to add up to the team's actual results (`app/impact.py`).
2. **On/off:** a small credit on offense for how the team does with the player on the floor vs. off.
3. **Small samples** are pulled toward a typical bench player. Plus-minus data in particular is
   [very noisy](https://kmedved.com/2020/08/06/nba-stabilization-rates-and-the-padding-approach/).
4. **Score:** `100 / (1 + e^(-0.9 z))`, where z is how many standard deviations the player is from the
   average rotation player. The formula and constants are in `app/grades.py`.

The weighting was checked by rating players on one season and predicting each team's next season from
its new roster, for the nine season pairs from 2016-17 to 2025-26. Correlation with actual results:

| Method | Offense | Defense |
|--------|---------|---------|
| On/off only | 0.59 | 0.12 |
| Hand-picked weights (first version) | 0.77 | 0.55 |
| Used here | 0.78 | 0.66 |

Defense is the weaker score: box scores miss most of what defenders do.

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
      players.py      combines the sources into one list of players
      espn.py         basic stats and accolades
      pbpstats.py     advanced stats
      impact.py       box-score rating (Box Plus/Minus 2.0 weights)
      grades.py       turns ratings into 0-100 scores
      fetch.py        shared web request helper
      cache.py        saves responses in data/
      stats.py        which stats are shown and how players are compared
      templates/      HTML
      static/         CSS and JavaScript
    tests/            pytest tests
    .github/          CI workflow and pull request template
