"""Markdown report."""
from .data import LOGO_URL


def render(summary, advice, image_name):
    first, second = summary
    a, b = summary[first], summary[second]
    lines = [
        f"# {first} {a['goals']}-{b['goals']} {second}",
        "",
        "## Numbers",
        "",
        f"| | {first} | {second} |",
        "|---|---|---|",
    ]
    rows = (
        ("Share of passes", "{pass_share:.0%}"),
        ("Shots", "{shots}"),
        ("Expected goals (xG)", "{xg:.2f}"),
        ("Expected threat (xT)", "{xt:.2f}"),
        ("PPDA (lower = more pressing)", "{ppda:.1f}"),
    )
    for label, form in rows:
        values = [form.format(**s) if s["ppda"] is not None else "n/a" for s in (a, b)]
        lines.append(f"| {label} | {values[0]} | {values[1]} |")
    lines += ["", "## Passing networks", "", f"![Passing networks]({image_name})", ""]
    lines += ["## Most threatening players (xT from passes and carries)", ""]
    for team, stats in summary.items():
        top = sorted(stats["xt_players"].items(), key=lambda item: -item[1])[:3]
        lines.append(f"- **{team}:** " + ", ".join(f"{name} ({value:.2f})" for name, value in top))
    lines += [
        "",
        "## Suggestions",
        "",
        "A suggestion appears only when a team is among the most unusual 15% of performances at the "
        "2018 World Cup.",
    ]
    for team, items in advice.items():
        lines += ["", f"### For {team}"]
        if not items:
            lines += ["", "Nothing unusual enough to suggest a change."]
        for number, item in enumerate(items, 1):
            lines += [
                "",
                f"**{number}. {item.title}**",
                "",
                f"- **Evidence:** {item.evidence}",
                f"- **Confidence:** {item.confidence}",
                f"- **Counterpoint:** {item.counterpoint}",
            ]
    lines += [
        "",
        "---",
        "",
        "These are hypotheses drawn from a single match, not verdicts. The data does not show "
        "instructions, injuries or fatigue.",
        "",
        "Data provided by [StatsBomb](https://github.com/statsbomb/open-data).",
        "",
        f'<img src="{LOGO_URL}" alt="StatsBomb" width="220">',
        "",
    ]
    return "\n".join(lines)
