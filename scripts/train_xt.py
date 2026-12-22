"""Rebuild the xT grid from every match of the 2018 FIFA World Cup."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pitchlight import data, xt  # noqa: E402

matches = data.fetch("matches/43/3.json")
grid = xt.train(data.events(match["match_id"]) for match in matches)
xt.GRID_FILE.write_text(json.dumps({
    "source": "StatsBomb Open Data, FIFA World Cup 2018",
    "matches": len(matches),
    "columns": xt.COLS,
    "rows": xt.ROWS,
    "grid": [round(value, 5) for value in grid],
}), encoding="utf-8")
print(f"{len(matches)} matches, max xT {max(grid):.3f}")
