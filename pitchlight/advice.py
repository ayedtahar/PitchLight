"""Written rules that turn metrics into suggestions.

A rule only speaks when a team is unusual compared with the tournament: among
the most extreme 15% of performances. One match is a small sample, so no rule
ever claims more than medium confidence.
"""
from dataclasses import dataclass

from . import benchmarks

UNUSUAL = 0.85  # more extreme than this share of the tournament
VERY_UNUSUAL = 0.925


@dataclass
class Advice:
    team: str
    title: str
    evidence: str
    confidence: str
    counterpoint: str
    strength: float  # share of tournament performances that are less extreme
    plain: str = ""  # the evidence without jargon
    figure: str = ""  # the figure that matters most in it


def confidence(strength):
    return "medium" if strength >= VERY_UNUSUAL else "low"


def lopsided_attack(team, opponent, stats, norms):
    value = benchmarks.measures(stats)["weak_lane"]
    if value is None:
        return None
    strength = benchmarks.above(norms["weak_lane"], value)
    if strength < UNUSUAL:
        return None
    lanes = stats["xt_lanes"]
    weak = min(lanes, key=lanes.get)
    return Advice(
        team,
        f"Make the {weak} channel a real threat",
        f"Only {value:.0%} of the threat (xT) from passes and carries started in the {weak} channel. "
        f"The weakest channel of a typical team gives {benchmarks.median(norms['weak_lane']):.0%}; "
        f"this is lower than {strength:.0%} of tournament performances.",
        confidence(strength),
        "The imbalance may be the plan, to target a weak defender or to protect a full-back.",
        strength,
        f"Only {value:.0%} of {team}'s danger started in the {weak} part of the pitch. For the least used part "
        f"of the pitch, {benchmarks.median(norms['weak_lane']):.0%} is usual.",
        f"{value:.0%}",
    )


def key_connector(team, opponent, stats, norms):
    value = benchmarks.measures(stats)["connector_share"]
    if value is None:
        return None
    strength = benchmarks.below(norms["connector_share"], value)
    if strength < UNUSUAL:
        return None
    network = stats["network"]
    creators = {n: c for n, c in network["involved"].items() if n not in network["defensive"]}
    name = max(creators, key=creators.get)
    return Advice(
        opponent,
        f"Cut the supply to {name}",
        f"{name} passed or received in {value:.0%} of {team}'s completed passes before their first "
        f"line-up change. The busiest midfielder or forward of a typical team reaches "
        f"{benchmarks.median(norms['connector_share']):.0%}; this is higher than {strength:.0%} of "
        "tournament performances.",
        confidence(strength),
        "Marking one player frees space elsewhere, and a high pass count does not mean dangerous passes.",
        strength,
        f"{name} played or received {value:.0%} of {team}'s completed passes, against "
        f"{benchmarks.median(norms['connector_share']):.0%} usually for the busiest midfielder or forward of a team.",
        f"{value:.0%}",
    )


def sterile_possession(team, opponent, stats, norms):
    value = benchmarks.measures(stats)["xg_per_shot"]
    if value is None or stats["pass_share"] < 0.55:
        return None
    strength = benchmarks.above(norms["xg_per_shot"], value)
    if strength < UNUSUAL:
        return None
    return Advice(
        team,
        "Turn possession into better chances",
        f"{stats['pass_share']:.0%} of all passes, but only {value:.3f} xG per shot without penalties "
        f"({stats['shots']} shots), against {benchmarks.median(norms['xg_per_shot']):.3f} typically. "
        f"This is lower than {strength:.0%} of tournament performances.",
        confidence(strength),
        "A team that is behind often has to shoot from anywhere against a packed defence.",
        strength,
        f"{team} made {stats['pass_share']:.0%} of all passes and had {stats['shots']} shots, but an average shot "
        f"had only a {value:.0%} chance of going in. {benchmarks.median(norms['xg_per_shot']):.0%} is usual.",
        f"{value:.0%}",
    )


def passive_press(team, opponent, stats, norms):
    value = benchmarks.measures(stats)["ppda"]
    if value is None:
        return None
    strength = benchmarks.below(norms["ppda"], value)
    if strength < UNUSUAL:
        return None
    return Advice(
        team,
        "Decide whether to press higher",
        f"{value:.1f} passes allowed per defensive action (PPDA), against "
        f"{benchmarks.median(norms['ppda']):.1f} typically. {opponent} were left alone more than in "
        f"{strength:.0%} of tournament performances.",
        confidence(strength),
        "Sitting deep can be deliberate, especially when leading or looking to counter-attack.",
        strength,
        f"{team} tried to win the ball back only after {value:.1f} passes of {opponent} on average. "
        f"{benchmarks.median(norms['ppda']):.1f} is usual.",
        f"{value:.1f}",
    )


def scoreline_gap(team, opponent, stats, norms):
    value = benchmarks.measures(stats)["finishing_gap"]
    strength = benchmarks.below(norms["finishing_gap"], value)
    if strength < UNUSUAL or value < 1.0:
        return None
    own = stats["goals"] - stats["own_goals_for"]
    if own > stats["xg"]:
        title = "Do not count on finishing like this again"
        counter = "Excellent finishers can score more than their chances are worth for a long time, but one match cannot show it."
    else:
        title = "Keep creating: the goals did not follow the chances"
        counter = "Repeatedly missing good chances can also be a real finishing problem."
    return Advice(
        team,
        title,
        f"{own} goals scored by {team} players from {stats['xg']:.2f} xG. The gap is wider than in "
        f"{strength:.0%} of tournament performances.",
        confidence(strength),
        counter,
        strength,
        f"{team} scored {own} goals. Their chances were worth {stats['xg']:.2f} goals.",
        f"{stats['xg']:.2f}",
    )


RULES = (lopsided_attack, key_connector, sterile_possession, passive_press, scoreline_gap)


def build(summary, norms, limit=3):
    """Suggestions for each team, most unusual first."""
    first, second = summary
    found = []
    for team, opponent in ((first, second), (second, first)):
        for rule in RULES:
            item = rule(team, opponent, summary[team], norms)
            if item:
                found.append(item)
    found.sort(key=lambda item: -item.strength)
    return {team: [a for a in found if a.team == team][:limit] for team in summary}
