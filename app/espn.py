"""Player stats and accolades from ESPN's public (undocumented) web API."""

from app import fetch
from app.fetch import SourceError

BASE_URL = "https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba"


def fetch_players():
    """Return {"season": "2026-27", "players": [...]} for the current season."""
    data = fetch.get_json(
        f"{BASE_URL}/statistics/byathlete",
        {
            "region": "us",
            "lang": "en",
            "contentorigin": "espn",
            "isqualified": "false",
            "page": 1,
            "limit": 1000,
            "sort": "offensive.avgPoints:desc",
        },
    )
    try:
        names = {category["name"]: category["names"] for category in data["categories"]}
        return {
            "season": data["requestedSeason"]["displayName"],
            "players": [parse_player(athlete, names) for athlete in data["athletes"]],
        }
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise SourceError(f"Unexpected ESPN stats format: {error!r}") from error


def parse_player(entry, names):
    athlete = entry["athlete"]
    stats = {}
    for category in entry["categories"]:
        stats.update(zip(names[category["name"]], category["values"], strict=True))

    shots = stats["fieldGoalsAttempted"]
    threes = stats["threePointFieldGoalsAttempted"]
    free_throws = stats["freeThrowsAttempted"]
    true_attempts = shots + 0.44 * free_throws
    effective_makes = stats["fieldGoalsMade"] + 0.5 * stats["threePointFieldGoalsMade"]

    return {
        "id": athlete["id"],
        "name": athlete["displayName"],
        "team": athlete.get("teamShortName") or "–",
        "changed_teams": len(athlete.get("teams") or []) > 1,
        "position": athlete.get("position", {}).get("abbreviation") or "–",
        "headshot": athlete.get("headshot", {}).get("href"),
        "gp": int(stats["gamesPlayed"]),
        "min": stats["avgMinutes"],
        "pts": stats["avgPoints"],
        "ast": stats["avgAssists"],
        "tov": stats["avgTurnovers"],
        "fg3m": stats["avgThreePointFieldGoalsMade"],
        # ESPN reports 0% for players with no attempts; None keeps that distinct from 0-for-5.
        "fg_pct": stats["fieldGoalPct"] if shots else None,
        "fg3_pct": stats["threePointFieldGoalPct"] if threes else None,
        "ft_pct": stats["freeThrowPct"] if free_throws else None,
        "efg_pct": 100 * effective_makes / shots if shots else None,
        "ts_pct": 100 * stats["points"] / (2 * true_attempts) if true_attempts else None,
        "ast_tov": stats["assists"] / stats["turnovers"] if stats["turnovers"] else None,
        "reb": stats["avgRebounds"],
        "stl": stats["avgSteals"],
        "blk": stats["avgBlocks"],
        "pf": stats["avgFouls"],
    }


def fetch_accolades(player_id):
    """Return career accolades, e.g. [{"name": "MVP", "count": "2x", "seasons": [...]}]."""
    data = fetch.get_json(f"{BASE_URL}/athletes/{player_id}/bio")
    try:
        # ESPN leaves "awards" out entirely for players who have none.
        return [
            {
                "name": award["name"],
                "count": award["displayCount"],
                "seasons": award["seasons"],
            }
            for award in data.get("awards") or []
        ]
    except (AttributeError, KeyError, TypeError) as error:
        raise SourceError(f"Unexpected ESPN bio format: {error!r}") from error
