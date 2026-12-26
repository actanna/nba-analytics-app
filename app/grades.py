"""Overall, offense and defense scores from 0 to 100.

impact = points per 100 possessions a player is worth, compared with an average NBA player:

    box     = box-score rating (impact.py)
    on_off  = ON_OFF_WEIGHT * on/off difference * n / (n + ON_OFF_PRIOR)
    impact  = ((box + on_off) * n + BENCH_RATING * BENCH_PRIOR) / (n + BENCH_PRIOR)

where n is possessions played. The two priors pull small samples toward "no effect" and toward a
typical bench player. Overall impact is offense plus defense. Then:

    z     = (impact - average) / standard deviation, among this season's rotation players
    score = 100 / (1 + e ** (-STEEPNESS * z))

An average rotation player scores 50. The curve never quite reaches 0 or 100, and it keeps the best
players apart, which a percentile would not.

The constants were chosen by rating players on one season and predicting every team's next season,
2016-17 to 2025-26. README.md has the results.
"""

from math import exp
from statistics import fmean, pstdev

SIDES = ("offense", "defense")
SCORES = ("overall", *SIDES)

# Rotation players: at least this many minutes per game played by the busiest team.
MIN_MINUTES_PER_GAME = 8

# On/off barely helped predict offense and made defense worse.
ON_OFF_WEIGHT = {"offense": 0.1, "defense": 0.0}
ON_OFF_PRIOR = 1000
BENCH_RATING = {"offense": -2.0, "defense": -1.5}
BENCH_PRIOR = 600

STEEPNESS = 0.9

# What a rating is made of, for the comparison page.
CATEGORIES = {
    "scoring": "Scoring volume and efficiency",
    "passing": "Assists",
    "turnovers": "Turnovers",
    "rebounding": "Rebounding",
    "steals_blocks": "Steals and blocks",
    "fouls": "Fouls",
    "team": "Team results and role",
    "on_off": "Team on the floor vs. off",
    "sample": "Small-sample adjustment",
}


def score(z):
    return 100 / (1 + exp(-STEEPNESS * z))


def impact_parts(box, on_off, possessions, side):
    """Return {category: points}, which add up to the player's impact on one side."""
    parts = dict(box)
    trust = possessions / (possessions + ON_OFF_PRIOR)
    parts["on_off"] = ON_OFF_WEIGHT[side] * trust * (on_off or 0)
    rating = sum(parts.values())
    pull = BENCH_PRIOR / (possessions + BENCH_PRIOR)
    parts["sample"] = pull * (BENCH_RATING[side] - rating)
    return parts


def add_scores(players):
    """Set "overall", "offense" and "defense" scores, "ranks" and "parts" on every player.

    Scores are None for players outside the rotation or without advanced stats.
    """
    busiest = max((player["gp"] for player in players), default=0)
    minimum = MIN_MINUTES_PER_GAME * busiest
    rated = [player for player in players if (player.get("total_min") or 0) >= minimum > 0]
    for player in players:
        player.update(dict.fromkeys(SCORES), ranks={}, parts={})
    if len(rated) < 2:
        return

    for player in rated:
        # off_change and def_change are points scored and allowed, so less is better on defense.
        on_off = {"offense": player["off_change"], "defense": -(player["def_change"] or 0)}
        for side in SIDES:
            player["parts"][side] = impact_parts(
                player["box"][side], on_off[side], player["off_poss"], side
            )
    for name in SCORES:
        sides = SIDES if name == "overall" else (name,)
        impacts = [sum(sum(player["parts"][side].values()) for side in sides) for player in rated]
        average, spread = fmean(impacts), pstdev(impacts)
        for player, impact in zip(rated, impacts, strict=True):
            player[name] = score((impact - average) / spread if spread else 0)
            player["ranks"][name] = 1 + sum(other > impact for other in impacts)

    # Show parts relative to the average rotation player, who scores 50.
    for side in SIDES:
        for category in CATEGORIES:
            average = fmean(player["parts"][side][category] for player in rated)
            for player in rated:
                player["parts"][side][category] -= average
