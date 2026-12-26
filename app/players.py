"""Combines ESPN stats, pbpstats advanced stats and scores into one list of players."""

import re
import unicodedata

from app import espn, pbpstats
from app.cache import cached
from app.fetch import SourceError
from app.grades import add_scores
from app.stats import ALL_STATS

HOUR = 60 * 60


def load_players(folder):
    """Return {"season", "players", "is_stale", "has_advanced"}.

    Raises SourceError without ESPN stats. Without pbpstats, advanced stats and scores are None.
    """
    basic, is_stale = cached(folder / "basic.json", HOUR, espn.fetch_players, SourceError)
    season = basic["season"]
    try:
        advanced, advanced_is_stale = cached(
            folder / f"ratings-{season}.json",
            HOUR,
            lambda: pbpstats.fetch_advanced(season),
            SourceError,
        )
    except SourceError:
        advanced, advanced_is_stale = [], False

    players = merge(basic["players"], advanced)
    add_scores(players)
    return {
        "season": season,
        "players": players,
        "is_stale": is_stale or advanced_is_stale,
        "has_advanced": bool(advanced),
    }


def merge(basic, advanced):
    """Add each player's advanced stats, matching by name because the sites use different ids."""
    by_name = _unique_names(advanced)
    basic_names = _unique_names(basic)
    players = []
    for player in basic:
        key = name_key(player["name"])
        extra = by_name.get(key, {}) if key in basic_names else {}
        merged = {stat.key: None for stat in ALL_STATS} | extra | player
        if player["changed_teams"]:
            # Totals cover both teams, so comparing them with one team would be wrong.
            for change in ("off_change", "def_change", "net_change"):
                merged[change] = None
        players.append(merged)
    return players


def _unique_names(players):
    """Return {name key: player}, leaving out names shared by two players."""
    found, repeated = {}, set()
    for player in players:
        key = name_key(player["name"])
        if key in found:
            repeated.add(key)
        found[key] = player
    return {key: player for key, player in found.items() if key not in repeated}


def name_key(name):
    """Ignore accents, punctuation, suffixes and word order: "Hansen Yang" = "Yang Hansen"."""
    plain = unicodedata.normalize("NFKD", name)
    plain = "".join(letter for letter in plain if not unicodedata.combining(letter)).lower()
    words = re.sub(r"[^a-z ]", "", plain.replace("-", " ")).split()
    return " ".join(sorted(word for word in words if word not in {"jr", "sr", "ii", "iii", "iv"}))
