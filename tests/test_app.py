import pytest

from app import cache


def test_home_page_lists_players(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "NBA Analytics" in response.text
    assert "2026-27" in response.text
    assert "Ana Star" in response.text


@pytest.mark.parametrize("path", ["/static/css/style.css", "/static/js/main.js"])
def test_static_files_load(client, path):
    assert client.get(path).status_code == 200


def test_compare_shows_stats_and_accolades(client):
    response = client.get("/compare?player=2&player=1")
    assert response.status_code == 200
    assert "Bo Bench vs Ana Star" in response.text
    assert "2x MVP" in response.text
    assert "None yet" in response.text


@pytest.mark.parametrize(
    "query",
    [
        "",
        "?player=1",
        "?player=1&player=1",
        "?player=1&player=../secret",
        "?player=1&player=2&player=3&player=4&player=5",
    ],
)
def test_compare_needs_two_to_four_known_players(client, query):
    response = client.get(f"/compare{query}")
    assert response.status_code == 400
    assert "Pick 2 to 4 players" in response.text


def test_stats_are_cached_between_requests(client, sources):
    client.get("/")
    client.get("/")
    assert len(sources["calls"]) == 3  # ESPN, and pbpstats players and teams


def test_sources_down_with_nothing_saved(client, sources):
    sources["down"] |= {"espn", "pbpstats"}
    response = client.get("/")
    assert response.status_code == 503
    assert "could not be loaded" in response.text


def test_sources_down_uses_saved_stats_and_says_so(client, sources, monkeypatch):
    client.get("/")
    sources["down"] |= {"espn", "pbpstats"}
    later = cache.time.time() + 7200
    monkeypatch.setattr(cache.time, "time", lambda: later)
    response = client.get("/")
    assert response.status_code == 200
    assert "may be out of date" in response.text


def test_missing_accolades_are_not_shown_as_none(client, sources):
    client.get("/")
    sources["down"] |= {"espn", "pbpstats"}
    response = client.get("/compare?player=1&player=2")
    assert response.status_code == 200
    assert "Could not be loaded" in response.text
    assert "None yet" not in response.text


def test_pbpstats_down_still_shows_basic_stats(client, sources):
    sources["down"].add("pbpstats")
    for path in ["/", "/compare?player=1&player=2"]:
        response = client.get(path)
        assert response.status_code == 200
        assert "Ana Star" in response.text
        assert "Scores and some advanced stats could not be loaded" in response.text


def test_compare_explains_scores(client):
    response = client.get("/compare?player=1&player=2")
    assert "Overall score" in response.text
    assert "#1" in response.text
    assert "Steals and blocks" in response.text
