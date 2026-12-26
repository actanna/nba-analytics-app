"""Which stats are shown, and how players are compared on them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stat:
    key: str
    label: str
    name: str
    better: str | None = "high"  # "high", "low", or None when neither is better
    decimals: int = 1
    kind: str = "number"  # "number" or "signed" (+3.1)


GROUPS = {
    "Scores": [
        Stat("overall", "OVR", "Overall score"),
        Stat("offense", "OFF", "Offense score"),
        Stat("defense", "DEF", "Defense score"),
    ],
    "Playing time": [
        Stat("gp", "GP", "Games played", better=None, decimals=0),
        Stat("min", "MIN", "Minutes per game", better=None),
    ],
    "Offense": [
        Stat("pts", "PTS", "Points per game"),
        Stat("ast", "AST", "Assists per game"),
        Stat("tov", "TO", "Turnovers per game", better="low"),
        Stat("fg_pct", "FG%", "Field goal percentage"),
        Stat("fg3m", "3PM", "Three-pointers made per game"),
        Stat("fg3_pct", "3P%", "Three-point percentage"),
        Stat("ft_pct", "FT%", "Free throw percentage"),
    ],
    "Defense": [
        Stat("reb", "REB", "Rebounds per game (offensive and defensive)"),
        Stat("stl", "STL", "Steals per game"),
        Stat("blk", "BLK", "Blocks per game"),
        Stat("pf", "PF", "Fouls per game", better="low"),
    ],
    "Advanced": [
        Stat("usg_pct", "USG%", "Usage: share of team plays used while on the floor", better=None),
        Stat("ts_pct", "TS%", "True shooting percentage"),
        Stat("efg_pct", "eFG%", "Effective field goal percentage"),
        Stat("ast_tov", "AST/TO", "Assists per turnover"),
        Stat("orb_pct", "ORB%", "Share of available offensive rebounds"),
        Stat("drb_pct", "DRB%", "Share of available defensive rebounds"),
        Stat("off_rtg", "ORTG", "Team points per 100 possessions, on the floor"),
        Stat("def_rtg", "DRTG", "Points allowed per 100 possessions, on the floor", better="low"),
        Stat("net_rtg", "NET", "Net rating, on the floor", kind="signed"),
        Stat("net_change", "ON/OFF", "Team net rating: on the floor vs. off", kind="signed"),
    ],
}

ALL_STATS = [stat for group in GROUPS.values() for stat in group]


def format_stat(value, stat):
    if value is None:
        return "–"
    sign = "+" if stat.kind == "signed" else ""
    return f"{value:{sign}.{stat.decimals}f}"


def compare(players):
    """Return {group: [(stat, [(text, is_best), ...]), ...]}, one cell per player."""
    return {
        group: [(stat, _compare_stat(players, stat)) for stat in stats]
        for group, stats in GROUPS.items()
    }


def _compare_stat(players, stat):
    # Compare rounded values, so two players who both show 27.4 count as tied.
    values = [player[stat.key] for player in players]
    rounded = [None if value is None else round(value, stat.decimals) for value in values]
    known = [value for value in rounded if value is not None]
    best = None
    if stat.better and len(set(known)) > 1:
        best = max(known) if stat.better == "high" else min(known)
    return [
        (format_stat(value, stat), best is not None and shown == best)
        for value, shown in zip(values, rounded, strict=True)
    ]
