"""Rebuild the tournament norms from every match of the 2018 FIFA World Cup.

Run train_xt.py first if the xT grid has changed.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pitchlight import benchmarks, data, metrics, xt  # noqa: E402

grid = xt.load_grid()
matches = data.fetch("matches/43/3.json")
values = benchmarks.collect(metrics.summary(data.events(m["match_id"]), grid) for m in matches)
benchmarks.NORMS_FILE.write_text(json.dumps({
    "source": "StatsBomb Open Data, FIFA World Cup 2018",
    "matches": len(matches),
    "values": values,
}), encoding="utf-8")
for name, series in values.items():
    print(f"{name}: n={len(series)} median={benchmarks.median(series):.3f}")
