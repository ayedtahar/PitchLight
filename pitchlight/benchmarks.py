"""How unusual a team's numbers are, compared with a whole tournament."""
import json
from pathlib import Path

NORMS_FILE = Path(__file__).with_name("norms.json")


def measures(stats):
    """The numbers each rule looks at; None when there is too little to judge."""
    result = dict.fromkeys(("weak_lane", "connector_share", "xg_per_shot", "ppda", "finishing_gap"))

    if stats["xt"] > 0:
        result["weak_lane"] = min(stats["xt_lanes"].values()) / stats["xt"]

    network = stats["network"]
    creators = [c for n, c in network["involved"].items() if n not in network["defensive"]]
    if network["passes"] >= 50 and creators:
        result["connector_share"] = max(creators) / network["passes"]

    if stats["shots"]:
        result["xg_per_shot"] = (stats["xg"] - stats["penalty_xg"]) / stats["shots"]

    result["ppda"] = stats["ppda"]
    result["finishing_gap"] = abs(stats["goals"] - stats["own_goals_for"] - stats["xg"])
    return result


def collect(summaries):
    """Sorted values of every measure across many match summaries."""
    norms = {}
    for summary in summaries:
        for stats in summary.values():
            for name, value in measures(stats).items():
                if value is not None:
                    norms.setdefault(name, []).append(round(value, 4))
    return {name: sorted(values) for name, values in norms.items()}


def load(key="values"):
    return json.loads(NORMS_FILE.read_text(encoding="utf-8"))[key]


def below(values, value):
    """Share of tournament values strictly lower than `value`."""
    return sum(v < value for v in values) / len(values)


def above(values, value):
    """Share of tournament values strictly higher than `value`."""
    return sum(v > value for v in values) / len(values)


def median(values):
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2
