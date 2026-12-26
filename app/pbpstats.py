"""Possession-based stats from pbpstats.com's public API."""

from concurrent.futures import ThreadPoolExecutor

from app import fetch, impact
from app.fetch import SourceError

URL = "https://api.pbpstats.com/get-totals/nba"


def fetch_advanced(season):
    """Return one dict of advanced stats per player for a season such as "2026-27"."""

    def totals(kind):
        params = {"Season": season, "SeasonType": "Regular Season", "Type": kind}
        return fetch.get_json(URL, params)

    with ThreadPoolExecutor(max_workers=2) as pool:
        players, teams = pool.map(totals, ["Player", "Team"])
    try:
        teams = {team["TeamId"]: team for team in teams["multi_row_table_data"]}
        rows = [row for row in players["multi_row_table_data"] if row.get("Minutes")]
        rows = [row for row in rows if row.get("OffPoss") and row.get("DefPoss")]
        ratings = impact.rate_players(rows, teams)
        return [
            parse_player(row, teams[row["TeamId"]]) | {"box": rating}
            for row, rating in zip(rows, ratings, strict=True)
        ]
    except (AttributeError, KeyError, TypeError, ZeroDivisionError) as error:
        raise SourceError(f"Unexpected pbpstats format: {error!r}") from error


def parse_player(row, team):
    off_poss, def_poss = row["OffPoss"], row["DefPoss"]
    # pbpstats leaves a stat out when the player has none of it.
    off_rtg, def_rtg = row.get("OnOffRtg", 0), row.get("OnDefRtg", 0)
    off_change = _on_off(off_rtg, off_poss, team["Points"], team["OffPoss"])
    def_change = _on_off(def_rtg, def_poss, team["OpponentPoints"], team["DefPoss"])
    known = off_change is not None and def_change is not None

    return {
        "name": row["Name"],
        "total_min": row["Minutes"],
        "off_poss": off_poss,
        "usg_pct": row.get("Usage", 0),
        "orb_pct": 100 * row.get("OffFGReboundPct", 0),
        "drb_pct": 100 * row.get("DefFGReboundPct", 0),
        "off_rtg": off_rtg,
        "def_rtg": def_rtg,
        "net_rtg": off_rtg - def_rtg,
        "off_change": off_change,
        "def_change": def_change,
        "net_change": off_change - def_change if known else None,
    }


def _on_off(on_rating, on_poss, team_points, team_poss):
    """Team rating with the player on the floor minus its rating with them off it."""
    off_poss = team_poss - on_poss
    if off_poss <= 0:
        return None
    off_points = team_points - on_rating * on_poss / 100
    return on_rating - 100 * off_points / off_poss
