"""Command line: python -m pitchlight MATCH_ID"""
import argparse
from pathlib import Path

from . import advice, benchmarks, data, metrics, moments, narrate, plot, report, xt


def main():
    parser = argparse.ArgumentParser(prog="pitchlight", description="Analyse one StatsBomb match.")
    parser.add_argument("match_id", type=int, help="StatsBomb match id, for example 8658")
    parser.add_argument("--out", type=Path, default=Path("reports"), help="output folder")
    narrate.add_option(parser)
    args = parser.parse_args()

    events, grid = data.events(args.match_id), xt.load_grid()
    summary = metrics.summary(events, grid)
    args.out.mkdir(parents=True, exist_ok=True)
    image = args.out / f"{args.match_id}-passing-networks.png"
    page = args.out / f"{args.match_id}.md"
    plot.networks(summary, image, data.logo())
    suggestions = advice.build(summary, benchmarks.load())
    changes = moments.changes(events, grid, benchmarks.load("swings"))
    story = narrate.section(report.points(suggestions)) if args.narrate else []
    page.write_text(report.render(summary, suggestions, changes, image.name, story), encoding="utf-8")
    print(page)


if __name__ == "__main__":
    main()
