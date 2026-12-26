from concurrent.futures import ThreadPoolExecutor

from flask import Blueprint, current_app, render_template, request

from app import espn
from app.cache import cached
from app.fetch import SourceError
from app.grades import CATEGORIES, MIN_MINUTES_PER_GAME, SCORES, SIDES
from app.players import load_players
from app.stats import GROUPS, compare

bp = Blueprint("main", __name__)

DAY = 24 * 60 * 60
MIN_PLAYERS = 2
MAX_PLAYERS = 4


def load_accolades(player_ids):
    """Return {player_id: accolades}, with None where they could not be loaded."""
    folder = current_app.config["DATA_DIR"] / "accolades"

    def load(player_id):
        try:
            accolades, _ = cached(
                folder / f"{player_id}.json",
                DAY,
                lambda: espn.fetch_accolades(player_id),
                SourceError,
            )
            return accolades
        except SourceError:
            return None

    with ThreadPoolExecutor(max_workers=MAX_PLAYERS) as pool:
        return dict(zip(player_ids, pool.map(load, player_ids), strict=True))


@bp.errorhandler(SourceError)
def stats_unavailable(error):
    current_app.logger.warning("%s", error)
    message = "Player stats could not be loaded from ESPN. Try again in a minute."
    return render_template("message.html", title="Stats unavailable", message=message), 503


@bp.get("/")
def index():
    return render_template(
        "index.html",
        **load_players(current_app.config["DATA_DIR"]),
        groups=GROUPS,
        min_minutes=MIN_MINUTES_PER_GAME,
        min_players=MIN_PLAYERS,
        max_players=MAX_PLAYERS,
    )


@bp.get("/compare")
def compare_players():
    data = load_players(current_app.config["DATA_DIR"])
    by_id = {player["id"]: player for player in data["players"]}
    # Only ids from the player list are used; dict.fromkeys drops repeats and keeps the order.
    chosen = [by_id[id_] for id_ in dict.fromkeys(request.args.getlist("player")) if id_ in by_id]
    if not MIN_PLAYERS <= len(chosen) <= MAX_PLAYERS:
        message = f"Pick {MIN_PLAYERS} to {MAX_PLAYERS} players from the table to compare them."
        return render_template("message.html", title="Pick players", message=message), 400
    return render_template(
        "compare.html",
        **data | {"players": chosen},
        groups=compare(chosen),
        score_names=SCORES,
        sides=SIDES,
        categories=CATEGORIES,
        min_minutes=MIN_MINUTES_PER_GAME,
        accolades=load_accolades([player["id"] for player in chosen]),
    )
