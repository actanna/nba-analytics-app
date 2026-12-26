import pytest

from app import espn, fetch
from app.cache import cached
from app.fetch import SourceError
from app.grades import SCORES, impact_parts, score
from app.impact import rate_players
from app.players import load_players, merge, name_key
from app.stats import compare
from tests.conftest import ADVANCED_RESPONSES, TEAM


@pytest.fixture
def players(sources, tmp_path):
    return {player["id"]: player for player in load_players(tmp_path)["players"]}


def cells(players, group, key):
    return next(cells for stat, cells in compare(players)[group] if stat.key == key)


def test_true_shooting(players):
    assert players["1"]["ts_pct"] == pytest.approx(100 * 300 / (2 * (200 + 0.44 * 50)))


def test_percentages_without_attempts_are_missing(players):
    assert players["2"]["fg3_pct"] is None
    assert players["3"]["ts_pct"] is None


def test_higher_is_better_for_points_and_lower_for_turnovers(players):
    pair = [players["1"], players["2"]]
    assert cells(pair, "Offense", "pts") == [("30.0", True), ("6.0", False)]
    assert cells(pair, "Offense", "tov") == [("4.0", False), ("1.0", True)]


def test_no_best_for_ties_playing_time_or_a_single_value(players):
    pair = [players["1"], players["2"]]
    assert cells(pair, "Defense", "stl") == [("1.0", False), ("1.0", False)]
    assert cells(pair, "Playing time", "min") == [("35.0", False), ("12.0", False)]
    assert cells(pair, "Offense", "fg3_pct") == [("40.0", False), ("–", False)]


def test_unexpected_espn_format_raises_source_error(monkeypatch):
    monkeypatch.setattr(fetch, "get_json", lambda *args: {"athletes": []})
    with pytest.raises(SourceError):
        espn.fetch_players()


def test_damaged_cache_file_is_replaced(tmp_path):
    path = tmp_path / "file.json"
    path.write_text("{half")
    assert cached(path, 60, lambda: "new", ValueError) == ("new", False)
    assert cached(path, 60, lambda: "newer", ValueError) == ("new", False)


def test_effective_field_goal_percentage(players):
    assert players["1"]["efg_pct"] == pytest.approx(100 * (100 + 0.5 * 30) / 200)


def test_on_off_compares_team_with_and_without_player(players):
    # On: +20 per 100 (600 to 500 points). Off: 500 to 550 points in 500 possessions, so -10.
    assert players["1"]["net_rtg"] == pytest.approx(20)
    assert players["1"]["net_change"] == pytest.approx(30)


def test_better_player_scores_higher_and_low_minutes_get_none(players):
    for name in SCORES:
        assert players["1"][name] > 50 > players["2"][name]
        assert players["1"]["ranks"][name] == 1
    assert players["3"]["overall"] is None  # 2 minutes
    assert players["4"]["overall"] is None  # not in pbpstats


def test_score_formula():
    assert score(0) == 50
    assert score(1) == pytest.approx(71.1, abs=0.1)
    assert score(1) + score(-1) == pytest.approx(100)
    assert score(2) < score(3) < score(4) < 100


def test_box_ratings_add_up_to_team_results():
    # The only team is also the league, so its rating is 0.
    team = TEAM | {"OpponentPoints": 1100}
    ratings = rate_players(ADVANCED_RESPONSES["Player"], {"9": team})
    for side in ("offense", "defense"):
        # Every player here has the same possessions, so a plain sum works.
        assert sum(sum(rating[side].values()) for rating in ratings) == pytest.approx(0)


def test_small_samples_are_pulled_toward_a_bench_player():
    few = sum(impact_parts({"scoring": 8}, None, 100, "offense").values())
    many = sum(impact_parts({"scoring": 8}, None, 5000, "offense").values())
    assert -2 < few < 1
    assert 6 < many < 8


def test_changed_teams_has_no_on_off(sources):
    basic = [{"name": "Ana Star", "changed_teams": True}]
    extra = [{"name": "Ana Star", "off_change": 1, "def_change": 1, "net_change": 0, "off_rtg": 9}]
    [player] = merge(basic, extra)
    assert player["net_change"] is None
    assert player["off_rtg"] == 9


def test_names_match_across_sites_unless_ambiguous():
    assert name_key("Yang Hansen") == name_key("Hansen Yang")
    assert name_key("Luka Dončić") == name_key("Luka Doncic")
    basic = [{"name": "Sam Lee", "changed_teams": False}]
    [player] = merge(
        basic, [{"name": "Sam Lee", "off_rtg": 1}, {"name": "Sam Lee Jr.", "off_rtg": 2}]
    )
    assert player["off_rtg"] is None
