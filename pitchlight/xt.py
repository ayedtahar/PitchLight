"""Expected threat (xT) on a 12x8 grid.

The value of a zone is the chance that a team holding the ball there goes on to
score: it either shoots, or moves the ball to another zone and tries again.
A failed pass counts as a move that leads nowhere.
"""
import json
from pathlib import Path

COLS, ROWS = 12, 8
GRID_FILE = Path(__file__).with_name("xt_grid.json")


def cell(location):
    x, y = location
    col = min(max(int(x / 120 * COLS), 0), COLS - 1)
    row = min(max(int(y / 80 * ROWS), 0), ROWS - 1)
    return row * COLS + col


def move(event):
    """Return (start, end, completed) for a pass or carry, else None.

    Set pieces are skipped so the grid describes open play.
    """
    kind = event["type"]["name"]
    if kind == "Carry":
        return event["location"], event["carry"]["end_location"], True
    if kind == "Pass":
        detail = event["pass"]
        if detail.get("type", {}).get("name") in {"Corner", "Free Kick", "Throw-in", "Kick Off", "Goal Kick"}:
            return None
        return event["location"], detail["end_location"], "outcome" not in detail
    return None


def train(matches, iterations=30):
    """Build the grid from an iterable of event lists."""
    size = COLS * ROWS
    shots, goals, moves = [0] * size, [0] * size, [0] * size
    transitions = [dict() for _ in range(size)]
    for events in matches:
        for event in events:
            if event.get("period") == 5:  # penalty shootout
                continue
            if event["type"]["name"] == "Shot":
                if event["shot"]["type"]["name"] != "Open Play":
                    continue
                zone = cell(event["location"])
                shots[zone] += 1
                goals[zone] += event["shot"]["outcome"]["name"] == "Goal"
                continue
            found = move(event)
            if found:
                start, end, completed = found
                zone = cell(start)
                moves[zone] += 1
                if completed:
                    target = cell(end)
                    transitions[zone][target] = transitions[zone].get(target, 0) + 1
    grid = [0.0] * size
    for _ in range(iterations):
        new = []
        for zone in range(size):
            total = shots[zone] + moves[zone]
            if not total:
                new.append(0.0)
                continue
            onward = sum(n * grid[t] for t, n in transitions[zone].items())
            new.append((goals[zone] + onward) / total)
        grid = new
    return grid


def load_grid():
    return json.loads(GRID_FILE.read_text(encoding="utf-8"))["grid"]


def added(event, grid):
    """Threat gained by a completed pass or carry; 0 for anything else."""
    found = move(event)
    if not found or not found[2]:
        return 0.0
    return max(grid[cell(found[1])] - grid[cell(found[0])], 0.0)
