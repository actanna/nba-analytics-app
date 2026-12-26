"""Box-score estimate of each player's worth, in points per 100 possessions above average.

Uses the published weights of Box Plus/Minus 2.0 by Daniel Myers, which were fit to 20 seasons of
plus-minus data: https://www.basketball-reference.com/about/bpm2.html
Weights slide from a point guard (1) to a center (5), and from a shot creator (1) to a receiver (5).
Each team's players are then shifted so that together they add up to the team's actual results.

Unlike the official BPM, team results are not adjusted for schedule or for playing with a lead, and
position is estimated from stats alone, so numbers differ a little from Basketball-Reference.
"""

from collections import defaultdict

# (at position 1, at position 5), per 100 team possessions.
TOTAL_WEIGHTS = {
    "points": (0.860, 0.860),
    "threes": (0.389, 0.389),
    "assists": (0.580, 1.034),
    "turnovers": (-0.964, -0.964),
    "off_rebounds": (0.613, 0.181),
    "def_rebounds": (0.116, 0.181),
    "steals": (1.369, 1.008),
    "blocks": (1.327, 0.703),
    "fouls": (-0.367, -0.367),
}
OFFENSE_WEIGHTS = {
    "points": (0.605, 0.605),
    "threes": (0.477, 0.477),
    "assists": (0.476, 0.476),
    "turnovers": (-0.579, -0.882),
    "off_rebounds": (0.606, 0.422),
    "def_rebounds": (-0.112, 0.103),
    "steals": (0.177, 0.294),
    "blocks": (0.725, 0.097),
    "fouls": (-0.439, -0.439),
}
# Cost of a shot (at role 1, at role 5). Free throws count as 0.44 of a shot.
TOTAL_SHOT_WEIGHT = (-0.560, -0.780)
OFFENSE_SHOT_WEIGHT = (-0.330, -0.472)
# Added per step of role above 3, and per step of position below 3.
TOTAL_ROLE, OFFENSE_ROLE = 1.387, 0.430
TOTAL_POSITION, OFFENSE_POSITION = -0.409, -0.849

POSITION_WEIGHTS = {
    "rebounds": 8.668,
    "steals": -2.486,
    "fouls": 0.992,
    "assists": -3.536,
    "blocks": 1.667,
}
# Position and role start from a guess worth this many possessions (about 50 minutes).
PRIOR_POSSESSIONS = 100

COLUMNS = {
    "points": "Points",
    "threes": "FG3M",
    "assists": "Assists",
    "turnovers": "Turnovers",
    "off_rebounds": "OffRebounds",
    "def_rebounds": "DefRebounds",
    "rebounds": "Rebounds",
    "steals": "Steals",
    "blocks": "Blocks",
    "fouls": "Fouls",
}

# How the weights are grouped when a rating is explained.
CATEGORIES = {
    "points": "scoring",
    "threes": "scoring",
    "assists": "passing",
    "turnovers": "turnovers",
    "off_rebounds": "rebounding",
    "def_rebounds": "rebounding",
    "steals": "steals_blocks",
    "blocks": "steals_blocks",
    "fouls": "fouls",
}


def rate_players(players, teams):
    """Return {"offense": {category: points}, "defense": {...}} for each player, in order.

    `players` and `teams` are raw pbpstats rows, with `teams` keyed by TeamId. The points in a
    player's categories add up to their rating on that side.
    """
    league_offense = 100 * _total(teams, "Points") / _total(teams, "OffPoss")
    league_defense = 100 * _total(teams, "OpponentPoints") / _total(teams, "DefPoss")
    rosters = defaultdict(list)
    for index, row in enumerate(players):
        rosters[row["TeamId"]].append(index)

    ratings = [None] * len(players)
    for team_id, indexes in rosters.items():
        team = teams[team_id]
        offense = 100 * team["Points"] / team["OffPoss"] - league_offense
        defense = league_defense - 100 * team["OpponentPoints"] / team["DefPoss"]
        roster = [players[index] for index in indexes]
        rated = _rate_team(roster, team, offense, defense)
        for index, rating in zip(indexes, rated, strict=True):
            ratings[index] = rating
    return ratings


def true_attempts(row):
    return row.get("FG2A", 0) + row.get("FG3A", 0) + 0.44 * row.get("FTA", 0)


def _total(teams, key):
    return sum(team[key] for team in teams.values())


def _rate_team(roster, team, team_offense, team_defense):
    played = [row["OffPoss"] for row in roster]
    points_per_attempt = team["Points"] / true_attempts(team)
    positions, roles = _positions_and_roles(roster, team, points_per_attempt)

    totals, offenses = [], []
    for row, position, role in zip(roster, positions, roles, strict=True):
        rates = {name: 100 * row.get(col, 0) / row["OffPoss"] for name, col in COLUMNS.items()}
        attempts = 100 * true_attempts(row) / row["OffPoss"]
        # Credit scoring as if every team shot equally well (1 point per attempt).
        rates["points"] -= (points_per_attempt - 1) * attempts
        below_wing = max(0, 3 - position)
        total = _weigh(rates, TOTAL_WEIGHTS, position)
        total["scoring"] += _slide(TOTAL_SHOT_WEIGHT, role) * attempts
        total["team"] = TOTAL_ROLE * (role - 3) + TOTAL_POSITION * below_wing
        offense = _weigh(rates, OFFENSE_WEIGHTS, position)
        offense["scoring"] += _slide(OFFENSE_SHOT_WEIGHT, role) * attempts
        offense["team"] = OFFENSE_ROLE * (role - 3) + OFFENSE_POSITION * below_wing
        totals.append(total)
        offenses.append(offense)

    # Five players share the floor, so ratings must average one fifth of the team's rating.
    total_shift = (team_offense + team_defense) / 5 - _average(totals, played)
    offense_shift = team_offense / 5 - _average(offenses, played)
    ratings = []
    for total, offense in zip(totals, offenses, strict=True):
        total["team"] += total_shift
        offense["team"] += offense_shift
        defense = {category: total[category] - offense[category] for category in total}
        ratings.append({"offense": offense, "defense": defense})
    return ratings


def _positions_and_roles(roster, team, points_per_attempt):
    """Estimate where each player falls from guard to center and from creator to receiver."""
    team_rates = {name: team[column] / team["OffPoss"] for name, column in COLUMNS.items()}
    # Points above a low bar set by the team's efficiency; used to spot shot creators.
    bar = points_per_attempt - 0.33
    team_above = (team["Points"] - bar * true_attempts(team)) / team["OffPoss"]

    positions, roles = [], []
    for row in roster:
        played = row["OffPoss"]
        # Share of the team's total while on the floor; 0.2 is an even share.
        share = {
            name: row.get(column, 0) / played / team_rates[name] for name, column in COLUMNS.items()
        }
        above = (row.get("Points", 0) - bar * true_attempts(row)) / played / team_above
        position = 2.130 + sum(w * share[name] for name, w in POSITION_WEIGHTS.items())
        role = 6.0 - 6.642 * share["assists"] - 8.544 * above
        everything = played + PRIOR_POSSESSIONS
        positions.append((position * played + 3.0 * PRIOR_POSSESSIONS) / everything)
        roles.append((role * played + 4.0 * PRIOR_POSSESSIONS) / everything)
    played = [row["OffPoss"] for row in roster]
    return _center(positions, played), _center(roles, played)


def _center(places, played):
    """Shift a team's positions or roles to average 3 while keeping each between 1 and 5."""
    shift = 0.0
    for _ in range(20):
        clipped = [min(5.0, max(1.0, place + shift)) for place in places]
        shift += 3.0 - sum(c * p for c, p in zip(clipped, played, strict=True)) / sum(played)
    return clipped


def _slide(weights, place):
    first, last = weights
    return first + (last - first) * (place - 1) / 4


def _weigh(rates, weights, position):
    points = dict.fromkeys(CATEGORIES.values(), 0.0)
    for name, pair in weights.items():
        points[CATEGORIES[name]] += _slide(pair, position) * rates[name]
    return points


def _average(ratings, played):
    points = sum(sum(rating.values()) * p for rating, p in zip(ratings, played, strict=True))
    return points / sum(played)
