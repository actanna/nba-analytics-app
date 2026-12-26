import pytest

from app import create_app, fetch

NAMES = {
    "general": ["gamesPlayed", "avgMinutes", "avgFouls", "avgRebounds"],
    "offensive": [
        "avgPoints",
        "avgAssists",
        "avgTurnovers",
        "avgThreePointFieldGoalsMade",
        "fieldGoalPct",
        "threePointFieldGoalPct",
        "freeThrowPct",
        "points",
        "fieldGoalsMade",
        "threePointFieldGoalsMade",
        "assists",
        "turnovers",
        "fieldGoalsAttempted",
        "threePointFieldGoalsAttempted",
        "freeThrowsAttempted",
    ],
    "defensive": ["avgSteals", "avgBlocks"],
}


def athlete(id_, name, general, offensive, defensive):
    """One player in the shape ESPN sends."""
    return {
        "athlete": {
            "id": id_,
            "displayName": name,
            "teamShortName": "LAL",
            "position": {"abbreviation": "G"},
        },
        "categories": [
            {"name": "general", "values": general},
            {"name": "offensive", "values": offensive},
            {"name": "defensive", "values": defensive},
        ],
    }


STAR = [30, 7, 4, 3, 50, 40, 90, 300, 100, 30, 70, 40, 200, 75, 50]
BENCH = [6, 1, 1, 0, 45, 0, 70, 60, 22, 0, 10, 10, 50, 0, 10]

STATS_RESPONSE = {
    "requestedSeason": {"displayName": "2026-27"},
    "categories": [{"name": name, "names": names} for name, names in NAMES.items()],
    "athletes": [
        athlete("1", "Ana Star", [10, 35, 2, 8], STAR, [1, 0.5]),
        athlete("2", "Bo Bench", [10, 12, 1, 3], BENCH, [1, 0.2]),
        athlete("3", "Cy Zero", [1, 2, 0, 0], [0] * 15, [0, 0]),
        athlete("4", "Di Four", [5, 20, 2, 4], [9] * 15, [1, 1]),
        athlete("5", "Ed Five", [5, 20, 2, 4], [9] * 15, [1, 1]),
    ],
}


COUNTS = ["FG2A", "FG3A", "FG3M", "FTA", "Assists", "Turnovers", "OffRebounds", "DefRebounds"]
COUNTS += ["Rebounds", "Steals", "Blocks", "Fouls"]


def advanced(name, minutes, off_rtg, def_rtg, points, counts):
    """One player in the shape pbpstats sends. It leaves out stats that are zero."""
    row = {"Name": name, "TeamId": "9", "Minutes": minutes, "OffPoss": 500, "DefPoss": 500}
    row |= {"OnOffRtg": off_rtg, "OnDefRtg": def_rtg, "Usage": 20, "Points": points}
    return row | {key: count for key, count in zip(COUNTS, counts, strict=True) if count}


TEAM = {"TeamId": "9", "Points": 1100, "OpponentPoints": 1050, "OffPoss": 1000, "DefPoss": 1000}
TEAM |= dict(zip(COUNTS, [600, 300, 100, 200, 250, 140, 100, 340, 440, 80, 50, 200], strict=True))
ADVANCED_RESPONSES = {
    "Player": [
        # Accent and word order differ from ESPN's "Ana Star".
        advanced("Star Aná", 350, 120, 100, 170, [80, 40, 16, 40, 45, 15, 8, 40, 48, 12, 6, 15]),
        advanced("Bo Bench", 120, 100, 110, 40, [40, 10, 2, 4, 5, 12, 4, 12, 16, 2, 1, 25]),
        advanced("Cy Zero", 2, 100, 100, 0, [0] * 12),
    ],
    "Team": [TEAM],
}
AWARDS = {"1": [{"name": "MVP", "displayCount": "2x", "seasons": ["2026", "2025"]}]}


@pytest.fixture
def sources(monkeypatch):
    """Replace both services with fixed data. Add "espn" or "pbpstats" to "down" for an outage."""
    state = {"down": set(), "calls": []}

    def fake_get(url, params=None):
        state["calls"].append(url)
        source = "pbpstats" if "pbpstats" in url else "espn"
        if source in state["down"]:
            raise fetch.SourceError("down")
        if source == "pbpstats":
            return {"multi_row_table_data": ADVANCED_RESPONSES[params["Type"]]}
        if url.endswith("statistics/byathlete"):
            return STATS_RESPONSE
        player_id = url.split("/")[-2]
        return {"awards": AWARDS[player_id]} if player_id in AWARDS else {"teamHistory": []}

    monkeypatch.setattr(fetch, "get_json", fake_get)
    return state


@pytest.fixture
def client(sources, tmp_path):
    return create_app({"DATA_DIR": tmp_path, "TESTING": True}).test_client()
