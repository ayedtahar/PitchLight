"""Written rules that turn metrics into suggestions.

One match is a small sample, so no rule ever claims more than medium confidence.
"""
from dataclasses import dataclass


@dataclass
class Advice:
    team: str
    title: str
    evidence: str
    confidence: str
    counterpoint: str
    strength: float  # how far past its threshold the rule is, used for ranking


def lopsided_attack(team, opponent, stats):
    total = stats["xt"]
    if total <= 0:
        return None
    shares = {lane: value / total for lane, value in stats["xt_lanes"].items()}
    weak, strong = min(shares, key=shares.get), max(shares, key=shares.get)
    if shares[weak] > 0.25 or shares[strong] < 0.40:
        return None
    return Advice(
        team,
        f"Make the {weak} channel a real threat",
        f"Only {shares[weak]:.0%} of the threat (xT) created by passes and carries started in the "
        f"{weak} channel, against {shares[strong]:.0%} in the {strong} channel.",
        "medium" if shares[weak] < 0.18 else "low",
        "The imbalance may be the plan, to target a weak defender or to protect a full-back.",
        (shares[strong] - shares[weak]) * 2,
    )


def key_connector(team, opponent, stats):
    network = stats["network"]
    # Defenders see a lot of the ball by nature, so marking them is rarely the answer.
    creators = {n: c for n, c in network["involved"].items() if n not in network["defensive"]}
    if network["passes"] < 50 or len(creators) < 2:
        return None
    ranked = sorted(creators.items(), key=lambda item: -item[1])
    (name, first), (second_name, second) = ranked[0], ranked[1]
    share = first / network["passes"]
    if share < 0.25 or first < second * 1.15:
        return None
    return Advice(
        opponent,
        f"Cut the supply to {name}",
        f"{name} passed or received in {share:.0%} of {team}'s completed passes before their first "
        f"line-up change ({first}, next midfielder or forward: {second_name} with {second}).",
        "medium" if first >= second * 1.3 else "low",
        "Marking one player frees space elsewhere, and a high pass count does not mean dangerous passes.",
        share * first / second,
    )


def sterile_possession(team, opponent, stats):
    if stats["pass_share"] < 0.55:
        return None
    open_xg = stats["xg"] - stats["penalty_xg"]
    if stats["shots"] == 0 or open_xg / stats["shots"] >= 0.10:
        return None
    return Advice(
        team,
        "Turn possession into better chances",
        f"{stats['pass_share']:.0%} of all passes, but {stats['shots']} shots worth "
        f"{open_xg:.2f} xG without penalties ({open_xg / stats['shots']:.3f} per shot).",
        "medium" if stats["shots"] >= 10 else "low",
        "A team that is behind often has to shoot from anywhere against a packed defence.",
        stats["pass_share"] + (0.10 - open_xg / stats["shots"]) * 10,
    )


def passive_press(team, opponent, stats):
    value = stats["ppda"]
    if value is None or value < 14:
        return None
    return Advice(
        team,
        "Decide whether to press higher",
        f"{opponent} completed their build-up with little disruption: {value:.1f} passes allowed per "
        "defensive action (PPDA).",
        "low",
        "Sitting deep can be deliberate, especially when leading or looking to counter-attack.",
        value / 20,
    )


def scoreline_gap(team, opponent, stats):
    own = stats["goals"] - stats["own_goals_for"]
    gap = own - stats["xg"]
    if abs(gap) < 1.0:
        return None
    if gap > 0:
        title = "Do not count on finishing like this again"
        counter = "Excellent finishers can beat xG for a long time, but one match cannot show it."
    else:
        title = "Keep creating: the goals did not follow the chances"
        counter = "Repeatedly missing good chances can also be a real finishing problem."
    return Advice(
        team,
        title,
        f"{own} goals scored by {team} players from {stats['xg']:.2f} xG ({gap:+.2f}).",
        "medium",
        counter,
        abs(gap),
    )


RULES = (lopsided_attack, key_connector, sterile_possession, passive_press, scoreline_gap)


def build(summary, limit=3):
    """Suggestions for each team, strongest first."""
    first, second = summary
    found = []
    for team, opponent in ((first, second), (second, first)):
        for rule in RULES:
            item = rule(team, opponent, summary[team])
            if item:
                found.append(item)
    found.sort(key=lambda item: -item.strength)
    return {team: [a for a in found if a.team == team][:limit] for team in summary}
