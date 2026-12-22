"""Numbers describing each team in one match."""
from collections import defaultdict

from . import xt

LANES = ("left", "centre", "right")


def teams(events):
    return [e["team"]["name"] for e in events if e["type"]["name"] == "Starting XI"]


def lane(y):
    """Channel of the pitch, seen by the attacking team."""
    return LANES[min(int(y / (80 / 3)), 2)]


def in_play(events):
    return [e for e in events if e.get("period") != 5]


def score(events):
    names = teams(events)
    goals = dict.fromkeys(names, 0)
    for event in in_play(events):
        kind = event["type"]["name"]
        if kind == "Own Goal For" or (kind == "Shot" and event["shot"]["outcome"]["name"] == "Goal"):
            goals[event["team"]["name"]] += 1
    return goals


def defensive_players(events, team):
    """Goalkeeper and defenders in the starting line-up."""
    return {
        entry["player"]["name"]
        for event in events
        if event["type"]["name"] == "Starting XI" and event["team"]["name"] == team
        for entry in event.get("tactics", {}).get("lineup", [])
        if entry["position"]["name"] == "Goalkeeper" or entry["position"]["name"].endswith("Back")
    }


def line_up_change(events, team):
    """First substitution or sending off of a team, or None."""
    for event in events:
        if event["team"]["name"] != team:
            continue
        card = (event.get("foul_committed") or event.get("bad_behaviour") or {}).get("card", {})
        if event["type"]["name"] == "Substitution" or card.get("name") in {"Red Card", "Second Yellow"}:
            return event
    return None


def passing_network(events, team):
    """Completed passes between starters, before the line-up first changes."""
    change = line_up_change(events, team)
    stop = change["index"] if change else float("inf")
    positions, involved, links = defaultdict(list), defaultdict(int), defaultdict(int)
    total = 0
    for event in in_play(events):
        if event["index"] >= stop or event["type"]["name"] != "Pass" or event["team"]["name"] != team:
            continue
        detail = event["pass"]
        if "outcome" in detail or "recipient" not in detail:
            continue
        passer, receiver = event["player"]["name"], detail["recipient"]["name"]
        positions[passer].append(event["location"])
        positions[receiver].append(detail["end_location"])
        involved[passer] += 1
        involved[receiver] += 1
        links[tuple(sorted((passer, receiver)))] += 1
        total += 1
    average = {
        name: (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))
        for name, points in positions.items()
    }
    return {
        "until": change["minute"] + 1 if change else None,
        "passes": total,
        "positions": average,
        "involved": dict(involved),
        "links": dict(links),
        "defensive": defensive_players(events, team),
    }


def ppda(events, team):
    """Opponent passes allowed per defensive action, high up the pitch.

    Lower means more intense pressing.
    """
    passes = actions = 0
    for event in in_play(events):
        kind = event["type"]["name"]
        if "location" not in event:
            continue
        x = event["location"][0]
        if event["team"]["name"] != team:
            passes += kind == "Pass" and x <= 72
        elif x >= 48:
            duel = kind == "Duel" and event["duel"]["type"]["name"] == "Tackle"
            actions += duel or kind in {"Interception", "Foul Committed", "Dribbled Past"}
    return passes / actions if actions else None


def summary(events, grid):
    result = {}
    goals = score(events)
    open_passes = {name: 0 for name in teams(events)}
    for event in in_play(events):
        if event["type"]["name"] == "Pass":
            open_passes[event["team"]["name"]] += 1
    all_passes = sum(open_passes.values())
    for team in teams(events):
        xg = penalty_xg = 0.0
        shots = own_goals = 0
        lanes = dict.fromkeys(LANES, 0.0)
        players = defaultdict(float)
        for event in in_play(events):
            if event["team"]["name"] != team:
                continue
            kind = event["type"]["name"]
            own_goals += kind == "Own Goal For"
            if kind == "Shot":
                shots += 1
                xg += event["shot"]["statsbomb_xg"]
                if event["shot"]["type"]["name"] == "Penalty":
                    penalty_xg += event["shot"]["statsbomb_xg"]
            gain = xt.added(event, grid)
            if gain:
                lanes[lane(event["location"][1])] += gain
                players[event["player"]["name"]] += gain
        result[team] = {
            "goals": goals[team],
            "own_goals_for": own_goals,
            "shots": shots,
            "xg": xg,
            "penalty_xg": penalty_xg,
            "pass_share": open_passes[team] / all_passes if all_passes else 0.0,
            "xt": sum(lanes.values()),
            "xt_lanes": lanes,
            "xt_players": dict(players),
            "ppda": ppda(events, team),
            "network": passing_network(events, team),
        }
    return result
