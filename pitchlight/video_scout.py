"""Habits of a team across several match videos.

    python -m pitchlight.video_scout matches/ --team red
    python -m pitchlight.video_scout matches/ --team red --shirt match3=white

The team is recognised by its shirt colour. A habit is something seen in nearly
every match, compared with the opponent of the day or with the start of the match.
"""
import argparse
import sys
from pathlib import Path

import numpy as np

from . import narrate, video
from .scout import FEWEST_MATCHES, needed

COLOURS = {
    "red": "#d02020", "blue": "#2040c0", "lightblue": "#80c0f0", "white": "#f5f5f5", "black": "#151515",
    "grey": "#808080", "green": "#30a040", "lightgreen": "#a0f080", "yellow": "#f0e030",
    "orange": "#f08020", "purple": "#703090", "pink": "#f090b0", "maroon": "#701525",
}
LEAST_FRAMES = 5
FARTHEST_COLOUR = 60  # real red shirts were about 50 from "red", other shirts 73 or more
LONG_MATCH = 40 * 60  # seconds of video needed to compare the start and the end

# measure: (margin, unit, statement when positive, advice, statement when negative, advice)
MEASURES = {
    "height": (3, "m", "plays higher up the pitch than its opponents", "Look for the space behind their defence.",
               "defends deeper than its opponents", "You will often have the ball: be patient when you attack."),
    "length": (2, "m", "is more stretched from back to front than its opponents",
               "Play between their lines.",
               "is more compact from back to front than its opponents", "Avoid the middle and switch the play."),
    "width": (3, "m", "spreads wider than its opponents", "Look for gaps between their players in the centre.",
              "stays narrower than its opponents", "Use the wings."),
    "side": (0.08, "%", "plays more on its left than on its right", "Reinforce your right side.",
             "plays more on its right than on its left", "Reinforce your left side."),
    "territory": (0.08, "%", "has more play in the final third than in its own third",
                  "Prepare to defend near your box.",
                  "has more play in its own third than in the final third", "Press high: the play is often there."),
    "late_height": (3, "m", "moves up in the last third of the match", "Keep fast players for the end of the match, to attack the space behind them.",
                    "drops back in the last third of the match", "Attack with more players at the end of the match."),
    "late_length": (2, "m", "gets more stretched in the last third of the match",
                    "Attack between their lines late in the match.",
                    "gets more compact in the last third of the match", "Try to score early."),
}


def hex_to_lab(code):
    """CIE colour on the 0-255 scale used for shirts, without needing the video tools."""
    code = code.lstrip("#")
    rgb = np.array([int(code[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    rgb = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    xyz = np.array([[0.4125, 0.3576, 0.1804], [0.2127, 0.7152, 0.0722], [0.0193, 0.1192, 0.9502]]) @ rgb
    f = xyz / np.array([0.9505, 1.0, 1.0888])
    f = np.where(f > 0.008856, np.cbrt(f), 7.787 * f + 16 / 116)
    return np.array([(116 * f[1] - 16) * 2.55, 500 * (f[0] - f[1]) + 128, 200 * (f[1] - f[2]) + 128])


def parse_colour(text):
    code = COLOURS.get(text.lower(), text)
    if len(code) != 7 or code[0] != "#" or any(c not in "0123456789abcdefABCDEF" for c in code[1:]):
        raise ValueError(f"Unknown colour '{text}'. Use a code such as #d02020, or: {', '.join(COLOURS)}")
    return code


def pick_team(centres, code):
    """Which of the two teams wears this colour, or None when it is not clear."""
    gaps = np.linalg.norm(np.asarray(centres) - hex_to_lab(code), axis=1)
    team = int(np.argmin(gaps))
    return team if gaps[team] < min(FARTHEST_COLOUR, 0.75 * gaps[1 - team]) else None


def match_measures(frames, team):
    """What the team did in one match; None where it cannot be told."""
    sides = video.attacking_right(frames)
    own, other = video.summarise(frames, team, sides), video.summarise(frames, 1 - team, sides)
    values = dict.fromkeys(MEASURES)
    if own["shape"] and other["shape"]:
        for key in ("height", "length", "width"):
            values[key] = own["shape"][key] - other["shape"][key]
    values["side"] = own["lanes"][0] - own["lanes"][2]
    values["territory"] = own["thirds"][2] - own["thirds"][0]
    first, last = frames[0]["time"], frames[-1]["time"]
    if last - first >= LONG_MATCH:
        third = (last - first) / 3
        start = video.summarise(frames, team, sides, first, first + third)
        end = video.summarise(frames, team, sides, last - third)
        if start and end and start["shape"] and end["shape"]:
            for key in ("height", "length"):
                values[f"late_{key}"] = end["shape"][key] - start["shape"][key]
    return values


def habits(matches):
    """Measures leaning clearly the same way in nearly every match, and how many were tested."""
    found, tested = [], 0
    for name, (margin, unit, up, up_advice, down, down_advice) in MEASURES.items():
        values = [m[name] for m in matches if m[name] is not None]
        if len(values) < FEWEST_MATCHES:
            continue
        tested += 1
        higher, lower = sum(v >= margin for v in values), sum(v <= -margin for v in values)
        count = max(higher, lower)
        if count >= needed(len(values)):
            average = abs(float(np.mean(values)))
            found.append({
                "statement": up if higher > lower else down,
                "advice": up_advice if higher > lower else down_advice,
                "gap": f"{average:.0f} m" if unit == "m" else f"{average * 100:.0f} points",
                "count": count,
                "matches": len(values),
            })
    return sorted(found, key=lambda h: -h["count"] / h["matches"]), tested

FIGURES = {
    "height": "{0} from its own goal on average, against {1} for the other team",
    "length": "{0} from front to back, against {1} for the other team",
    "width": "{0} from side to side, against {1} for the other team",
    "side": "{0} of the play was there, against {1} on the other side",
    "territory": "{0} of the play was there, against {1} at the other end",
}


def stands_out(frames, sides, limit=3):
    """How each team differed from the other in one match: (team, seen, advice against it, main figure)."""
    both = [video.summarise(frames, team, sides) for team in (0, 1)]
    result = []
    for team in (0, 1):
        own, other, rows = both[team], both[1 - team], []
        pairs = {}
        if own["shape"] and other["shape"]:
            pairs = {key: (own["shape"][key], other["shape"][key]) for key in ("height", "length", "width")}
        pairs["side"] = own["lanes"][0], own["lanes"][2]
        pairs["territory"] = own["thirds"][2], own["thirds"][0]
        for key, (mine, against) in pairs.items():
            margin, unit, up, up_advice, down, down_advice = MEASURES[key]
            if abs(mine - against) < margin:
                continue
            higher = mine > against
            if unit == "%" and not higher:  # say the larger share first, like the sentence does
                mine, against = against, mine
            mine, against = (f"{v:.0f} m" if unit == "m" else f"{v:.0%}" for v in (mine, against))
            statement = (up if higher else down).replace("its opponents", "the other team")
            rows.append((team, f"{statement}: {FIGURES[key].format(mine, against)}", up_advice if higher else down_advice, mine))
        result += rows[:limit]
    return result


def match_points(rows, when="In one match"):
    """What a language model may put into words about one match, or one passage."""
    return [
        (f"Against team {name}",
         [narrate.Point(f"a coach whose team will soon play against team {name}", f"{when}, team {name} {seen}.",
                        advice, figure) for team, seen, advice, figure in rows if team == number])
        for number, name in enumerate("AB")
    ]


def points(found):
    """What a language model may put into words about a team's habits."""
    return [(None, [
        narrate.Point("a coach whose team will soon play against this opponent",
                      f"The opponent {h['statement']} in {h['count']} of {h['matches']} matches. "
                      f"The average gap is {h['gap']}.", h["advice"], f"{h['count']} of {h['matches']}")
        for h in found
    ])]


def render(team, used, skipped, found, tested, story=()):
    lines = [f"# Video habits: team in {team}", "", f"{len(used)} matches used: {', '.join(used)}.", ""]
    if skipped:
        lines += ["Left out: " + "; ".join(f"{name} ({reason})" for name, reason in skipped) + ".", ""]
    lines += story
    lines += ["## Habits", ""]
    if found:
        lines += ["| The team... | How often | Average gap | Advice against it |", "|---|---|---|---|"]
        lines += [f"| {h['statement']} | {h['count']} of {h['matches']} matches | {h['gap']} | {h['advice']} |"
                  for h in found]
    else:
        lines.append("Nothing came back often enough to be called a habit.")
    lines += [
        "",
        "## How much to trust this",
        "",
        f"{tested} of {len(MEASURES)} measures could be tested. Each has up to about one chance in eight of standing "
        "out by luck, so treat a single habit with care and check it on the videos.",
        "",
        "Only players on screen are measured. The play is seen where the camera points, whoever has the ball, "
        "so \"plays on its left\" may also mean that opponents attack there. The start and the end of a match are "
        f"compared only for videos of at least {LONG_MATCH // 60} minutes.",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(prog="pitchlight.video_scout", description="A team's habits from match videos.")
    parser.add_argument("videos", nargs="+", type=Path, help="one video per match, or folders of videos")
    parser.add_argument("--team", required=True, help="shirt colour: a name such as red, or a code such as #d02020")
    parser.add_argument("--shirt", action="append", default=[], metavar="VIDEO=COLOUR",
                        help="shirt worn in one match, when it differs (file name without extension)")
    parser.add_argument("--every", type=float, default=2.0, help="seconds between two frames (default 2)")
    narrate.add_option(parser)
    parser.add_argument("--out", type=Path, default=Path("reports"), help="output folder")
    args = parser.parse_args()

    files = video.find_videos(args.videos)
    try:
        usual = parse_colour(args.team)
        shirts = {name: parse_colour(colour) for name, _, colour in (s.rpartition("=") for s in args.shirt)}
    except ValueError as error:
        sys.exit(str(error))
    unknown = set(shirts) - {p.stem for p in files}
    if unknown:
        sys.exit(f"--shirt names no video here: {', '.join(sorted(unknown))}")
    if len(files) < FEWEST_MATCHES:
        sys.exit(f"{len(files)} videos given; at least {FEWEST_MATCHES} matches are needed to speak of habits.")

    used, skipped, matches, models = [], [], [], []
    for path in files:
        print(path.name, file=sys.stderr)
        frames, centres, _, _ = video.measure(path, args.every, models)
        if len(frames) < LEAST_FRAMES:
            skipped.append((path.stem, "too few usable frames"))
            continue
        team = pick_team(centres, shirts.get(path.stem, usual))
        if team is None:
            seen = " and ".join(video.colour_code(c) for c in centres)
            skipped.append((path.stem, f"team not recognised, shirts seen: {seen}"))
            continue
        used.append(path.stem)
        matches.append(match_measures(frames, team))
    if len(matches) < FEWEST_MATCHES:
        reasons = "; ".join(f"{name}: {reason}" for name, reason in skipped)
        sys.exit(f"Only {len(matches)} usable matches, {FEWEST_MATCHES} are needed. {reasons}")

    args.out.mkdir(parents=True, exist_ok=True)
    page = args.out / f"video-habits-{args.team.lstrip('#').lower()}.md"
    found, tested = habits(matches)
    story = narrate.section(points(found)) if args.narrate else []
    page.write_text(render(args.team, used, skipped, found, tested, story), encoding="utf-8")
    print(page)


if __name__ == "__main__":
    main()
