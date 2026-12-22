"""What changed after goals, sendings off and substitutions.

Each moment is compared over the 15 minutes before and after it. A change is
reported only if it is larger than 85% of the changes seen at any time in a
match, because numbers this short swing a lot on their own.
"""
from . import benchmarks, metrics, xt

WINDOW = 15 * 60
SHORTEST = 10 * 60
UNUSUAL = 0.85
MEASURES = ("pass_share", "threat", "ppda")


def timeline(events):
    """(seconds of play since kick-off, event) pairs, without the shootout."""
    played = metrics.in_play(events)
    offsets, start = {}, 0.0
    for period in sorted({e["period"] for e in played}):
        offsets[period] = start
        start += max(_seconds(e) for e in played if e["period"] == period)
    return [(offsets[e["period"]] + _seconds(e), e) for e in played], start


def _seconds(event):
    hours, minutes, seconds = event["timestamp"].split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def key_moments(clock):
    """Goals, sendings off and substitutions, in order."""
    moments = []
    for time, event in clock:
        kind, team = event["type"]["name"], event["team"]["name"]
        minute = event["minute"] + 1
        card = (event.get("foul_committed") or event.get("bad_behaviour") or {}).get("card", {})
        if kind == "Own Goal For" or (kind == "Shot" and event["shot"]["outcome"]["name"] == "Goal"):
            label = f"{team} scored"
        elif card.get("name") in {"Red Card", "Second Yellow"}:
            label = f"{team} had {event['player']['name']} sent off"
        elif kind == "Substitution":
            swap = f"{event['substitution']['replacement']['name']} for {event['player']['name']}"
            last = moments[-1] if moments else None
            if last and last.get("swaps") and last["team"] == team and time - last["time"] <= 180:
                last["swaps"].append(swap)
                continue
            moments.append({"time": time, "minute": minute, "team": team, "swaps": [swap]})
            continue
        else:
            continue
        moments.append({"time": time, "minute": minute, "team": team, "label": label})
    for moment in moments:
        if "swaps" in moment:
            moment["label"] = f"{moment['team']} substitution ({', '.join(moment['swaps'])})"
    return moments


def window(clock, team, start, end, grid):
    """A team's numbers between two times; None where there is too little play."""
    events = [event for time, event in clock if start <= time < end]
    passes = [e["team"]["name"] == team for e in events if e["type"]["name"] == "Pass"]
    if len(passes) < 40:
        return dict.fromkeys(MEASURES)
    threat = sum(xt.added(e, grid) for e in events if e["team"]["name"] == team)
    return {
        "pass_share": sum(passes) / len(passes),
        "threat": threat / (end - start) * 900,  # xT per 15 minutes
        "ppda": metrics.ppda(events, team),
    }


def swings(clock, length, team, time, grid):
    """(before, after) around `time` for each measure, or {} if a side is too short."""
    start, end = max(time - WINDOW, 0), min(time + WINDOW, length)
    if time - start < SHORTEST or end - time < SHORTEST:
        return {}
    before = window(clock, team, start, time, grid)
    after = window(clock, team, time, end, grid)
    return {m: (before[m], after[m]) for m in MEASURES if before[m] is not None and after[m] is not None}


def size(measure, before, after):
    """How big a change is, whichever its direction."""
    if measure == "ppda":
        return abs(after - before) / (after + before)
    return abs(after - before)


def usual_swings(matches, grid):
    """Sizes of the changes seen at every fifth minute of many matches."""
    sizes = {measure: [] for measure in MEASURES}
    for events in matches:
        clock, length = timeline(events)
        for team in metrics.teams(events):
            for time in range(SHORTEST, int(length - SHORTEST) + 1, 300):
                for measure, (before, after) in swings(clock, length, team, time, grid).items():
                    sizes[measure].append(round(size(measure, before, after), 4))
    return {measure: sorted(values) for measure, values in sizes.items()}


def describe(team, measure, before, after):
    if measure == "pass_share":
        verb = "rose" if after > before else "fell"
        return f"{team}'s share of passes {verb} from {before:.0%} to {after:.0%}"
    if measure == "threat":
        verb = "rose" if after > before else "fell"
        return f"{team}'s threat (xT per 15 minutes) {verb} from {before:.2f} to {after:.2f}"
    verb = "pressed harder" if after < before else "pressed less"
    return f"{team} {verb} (PPDA {before:.1f} to {after:.1f})"


def changes(events, grid, usual, limit=5):
    """The most unusual changes around key moments, in match order."""
    clock, length = timeline(events)
    first, second = metrics.teams(events)
    moments = key_moments(clock)
    found = []
    for moment in moments:
        acting = moment["team"]
        other = second if acting == first else first
        for team in (acting, other):
            for measure, (before, after) in swings(clock, length, team, moment["time"], grid).items():
                if measure == "pass_share" and team != acting:
                    continue  # the mirror image of the other team's share
                strength = benchmarks.below(usual[measure], size(measure, before, after))
                if strength >= UNUSUAL:
                    found.append({
                        "minute": moment["minute"],
                        "moment": moment["label"],
                        "change": describe(team, measure, before, after),
                        "strength": strength,
                        "also": [
                            m["minute"] for m in moments
                            if m is not moment and abs(m["time"] - moment["time"]) < WINDOW
                        ],
                        "key": (team, measure),
                        "time": moment["time"],
                    })
    # One swing often shows up around several neighbouring moments: keep the strongest.
    kept = []
    for item in sorted(found, key=lambda f: -f["strength"]):
        if not any(k["key"] == item["key"] and abs(k["time"] - item["time"]) < WINDOW for k in kept):
            kept.append(item)
    return sorted(kept[:limit], key=lambda f: f["time"])
