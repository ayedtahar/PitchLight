"""Opponent report: what a team does match after match.

    python -m pitchlight.scout COMPETITION_ID SEASON_ID "Team name"

A habit is something the team does above (or below) the typical value of the
tournament in nearly all of its matches.
"""
import argparse
import sys
from collections import Counter
from math import comb
from pathlib import Path

from . import benchmarks, data, metrics, moments, narrate, xt

FEWEST_MATCHES = 4
CHANCE = 0.13  # highest acceptable odds of a habit appearing by coin flips
REGULAR = 0.7  # share of matches for a player habit
MIRROR = {"left": "right", "centre": "centre", "right": "left"}

# measure: (label, number format, advice when high, advice when low)
MEASURES = {
    **{
        f"attack_{lane}": (
            f"Share of their threat from their {lane} channel", "{:.0%}",
            f"Reinforce your {MIRROR[lane]} side when defending." if lane != "centre"
            else "Protect the middle first and let them go wide.",
            f"You can commit fewer players to your {MIRROR[lane]} side." if lane != "centre"
            else "Defend the flanks first.",
        )
        for lane in metrics.LANES
    },
    **{
        f"conceded_{lane}": (
            f"Share of opponents' threat through their {lane} channel", "{:.0%}",
            f"Attack their {lane} side." if lane != "centre" else "Attack them through the middle.",
            f"Do not expect much from attacking their {lane} side." if lane != "centre" else "Go around them, using the wings.",
        )
        for lane in metrics.LANES
    },
    "pass_share": ("Share of passes", "{:.0%}",
                   "Prepare to spend long spells without the ball.", "Prepare to build the play yourselves."),
    "ppda": ("PPDA (higher = less pressing)", "{:.1f}",
             "Expect time to build from the back.", "Practise playing out under pressure."),
    "xg": ("Expected goals created", "{:.2f}",
           "Limit the quality of their chances before chasing the ball.", "You can afford to take more risks."),
    "xg_conceded": ("Expected goals conceded", "{:.2f}",
                    "Be direct: they give up good chances.", "Be patient: clear chances will be rare."),
    "shots": ("Shots", "{:.1f}", "Block shooting positions early.", "Keep them away from the box and stay calm."),
    "shots_conceded": ("Shots conceded", "{:.1f}", "Shoot when you can.", "Make every shot count."),
    "late_threat": ("Share of their threat after minute 70", "{:.0%}",
                    "Keep fresh defenders for the end.", "Push late: their attack tends to fade."),
    "late_conceded": ("Share of opponents' threat after minute 70", "{:.0%}",
                      "Keep fresh attackers for the end.", "Try to score early."),
}

# the same measures without jargon; {0} is the team's average, {1} the usual value and {2} the team
PLAIN = {
    **{f"attack_{lane}": f"{{0}} of the danger {{2}} create comes from their {lane} side; {{1}} is usual."
       for lane in ("left", "right")},
    "attack_centre": "{0} of the danger {2} create comes through the middle; {1} is usual.",
    **{f"conceded_{lane}": f"{{0}} of the danger against {{2}} comes on their {lane} side; {{1}} is usual."
       for lane in ("left", "right")},
    "conceded_centre": "{0} of the danger against {2} comes through the middle; {1} is usual.",
    "pass_share": "{2} make {0} of the passes in their matches; {1} is usual.",
    "ppda": "{2} try to win the ball back after {0} passes of their opponents; {1} is usual.",
    "xg": "The chances {2} create are worth {0} goals per match; {1} is usual.",
    "xg_conceded": "The chances {2} give up are worth {0} goals per match; {1} is usual.",
    "shots": "{2} have {0} shots per match; {1} is usual.",
    "shots_conceded": "{2} give up {0} shots per match; {1} is usual.",
    "late_threat": "{0} of the danger {2} create comes after minute 70; {1} is usual.",
    "late_conceded": "{0} of the danger against {2} comes after minute 70; {1} is usual.",
}


def needed(matches):
    """Fewest matches out of `matches` on the same side to call it a habit."""
    for count in range(matches // 2 + 1, matches + 1):
        odds = 2 * sum(comb(matches, k) for k in range(count, matches + 1)) / 2 ** matches
        if odds <= CHANCE:
            return count
    return None


def late_share(events, team, grid):
    clock, _ = moments.timeline(events)
    total = late = 0.0
    for _, event in clock:
        if event["team"]["name"] == team:
            gain = xt.added(event, grid)
            total += gain
            if event["period"] >= 2 and event["minute"] >= 70:
                late += gain
    return late / total if total else None


def measure(events, summary, team, opponent, grid):
    """The measures of one team in one match."""
    own, other = summary[team], summary[opponent]
    values = {
        "pass_share": own["pass_share"], "ppda": own["ppda"], "xg": own["xg"], "xg_conceded": other["xg"],
        "shots": own["shots"], "shots_conceded": other["shots"],
        "late_threat": late_share(events, team, grid),
        "late_conceded": late_share(events, opponent, grid),
    }
    for lane in metrics.LANES:
        values[f"attack_{lane}"] = own["xt_lanes"][lane] / own["xt"] if own["xt"] else None
        # the opponent's right is this team's left
        values[f"conceded_{lane}"] = (
            other["xt_lanes"][MIRROR[lane]] / other["xt"] if other["xt"] else None
        )
    return values


def habits(mine, everyone):
    """Measures on the same side of the typical value in nearly every match."""
    found = []
    for name, (label, form, high, low) in MEASURES.items():
        values = [match[name] for match in mine if match[name] is not None]
        threshold = needed(len(values)) if len(values) >= FEWEST_MATCHES else None
        if not threshold:
            continue
        typical = benchmarks.median(sorted(everyone[name]))
        higher = sum(v > typical for v in values)
        lower = sum(v < typical for v in values)
        count = max(higher, lower)
        if count >= threshold:
            found.append({
                "label": label,
                "plain": PLAIN[name],
                "average": form.format(sum(values) / len(values)),
                "typical": form.format(typical),
                "direction": "above" if higher > lower else "below",
                "count": count,
                "matches": len(values),
                "advice": high if higher > lower else low,
            })
    return sorted(found, key=lambda h: -h["count"] / h["matches"])


def player_habits(summaries, team):
    """Players who stand out in most of the team's matches."""
    dangerous, busiest = Counter(), Counter()
    for summary in summaries:
        stats = summary[team]
        dangerous.update(sorted(stats["xt_players"], key=lambda p: -stats["xt_players"][p])[:3])
        network = stats["network"]
        creators = {n: c for n, c in network["involved"].items() if n not in network["defensive"]}
        if creators:
            busiest[max(creators, key=creators.get)] += 1
    total = len(summaries)
    found = []
    for name, count in dangerous.most_common():
        if count / total >= REGULAR:
            found.append((name, f"among their three most dangerous passers and carriers in {count} of {total} matches",
                          "Plan extra cover for this player."))
    for name, count in busiest.most_common(1):
        if count / total >= REGULAR:
            found.append((name, f"their busiest midfielder or forward in {count} of {total} matches",
                          "Press this player to disturb their build-up."))
    return found


def points(team, found, players):
    """What a language model may put into words."""
    reader = f"a coach whose team will soon play against {team}"
    result = []
    for h in found:
        often = f"{h['count']} of {h['matches']}"
        side = "more" if h["direction"] == "above" else "less"
        seen = f"{h['plain'].format(h['average'], h['typical'], team)} It was {side} than usual in {often} matches."
        result.append(narrate.Point(reader, seen, h["advice"], often))
    for name, fact, advice in players:
        often = fact[fact.rindex(" in ") + 4:].removesuffix(" matches")
        result.append(narrate.Point(reader, f"{name} of {team} was {fact}.", advice, often))
    return [(None, result)]


def render(team, opponents, found, players, tested, story=()):
    lines = [
        f"# Opponent report: {team}",
        "",
        f"{len(opponents)} matches, against {', '.join(opponents)}.",
        "",
        *story,
        "## Team habits",
        "",
    ]
    if found:
        lines += ["| Habit | Their average | Typical | How often | Advice against them |", "|---|---|---|---|---|"]
        lines += [
            f"| {h['label']} | {h['average']} | {h['typical']} | {h['direction']} in {h['count']} of "
            f"{h['matches']} | {h['advice']} |"
            for h in found
        ]
    else:
        lines.append("No habit stood out.")
    lines += ["", "## Players to watch", ""]
    lines += [f"- **{name}:** {fact}. {advice}" for name, fact, advice in players] or ["No player stood out."]
    lines += [
        "",
        "## How much to trust this",
        "",
        f"{tested} measures were tested, so one or two may stand out by luck alone. A few matches against "
        "different opponents are still a small sample. Check each habit on video before relying on it.",
        "",
        "Data provided by [StatsBomb](https://github.com/statsbomb/open-data).",
        "",
        f'<img src="{data.LOGO_URL}" alt="StatsBomb" width="220">',
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(prog="pitchlight.scout", description="Report on a team's habits.")
    parser.add_argument("competition_id", type=int, help="for example 43 (FIFA World Cup)")
    parser.add_argument("season_id", type=int, help="for example 106 (2022)")
    parser.add_argument("team", help='for example "France"')
    parser.add_argument("--out", type=Path, default=Path("reports"), help="output folder")
    narrate.add_option(parser)
    args = parser.parse_args()

    matches = data.fetch(f"matches/{args.competition_id}/{args.season_id}.json")
    matches.sort(key=lambda m: (m["match_date"], m["match_id"]))
    names = {m[side][f"{side}_name"] for m in matches for side in ("home_team", "away_team")}
    if args.team not in names:
        sys.exit(f"Unknown team. Choose from: {', '.join(sorted(names))}")
    played = sum(args.team in (m["home_team"]["home_team_name"], m["away_team"]["away_team_name"])
                 for m in matches)
    if played < FEWEST_MATCHES:
        sys.exit(f"{args.team} has {played} matches; at least {FEWEST_MATCHES} are needed.")

    grid = xt.load_grid()
    everyone = {name: [] for name in MEASURES}
    mine, summaries, opponents = [], [], []
    for match in matches:  # every match sets what is typical
        events = data.events(match["match_id"])
        summary = metrics.summary(events, grid)
        first, second = summary
        for team, opponent in ((first, second), (second, first)):
            values = measure(events, summary, team, opponent, grid)
            for name, value in values.items():
                if value is not None:
                    everyone[name].append(value)
            if team == args.team:
                mine.append(values)
                summaries.append(summary)
                opponents.append(opponent)

    args.out.mkdir(parents=True, exist_ok=True)
    slug = args.team.lower().replace(" ", "-")
    page = args.out / f"scouting-{slug}-{args.competition_id}-{args.season_id}.md"
    found, players = habits(mine, everyone), player_habits(summaries, args.team)
    story = narrate.section(points(args.team, found, players)) if args.narrate else []
    page.write_text(render(args.team, opponents, found, players, len(MEASURES), story), encoding="utf-8")
    print(page)


if __name__ == "__main__":
    main()
