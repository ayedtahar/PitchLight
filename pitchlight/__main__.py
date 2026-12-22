"""Command line: python -m pitchlight MATCH_ID"""
import argparse
from pathlib import Path

from . import advice, benchmarks, data, metrics, plot, report, xt


def main():
    parser = argparse.ArgumentParser(prog="pitchlight", description="Analyse one StatsBomb match.")
    parser.add_argument("match_id", type=int, help="StatsBomb match id, for example 8658")
    parser.add_argument("--out", type=Path, default=Path("reports"), help="output folder")
    args = parser.parse_args()

    summary = metrics.summary(data.events(args.match_id), xt.load_grid())
    args.out.mkdir(parents=True, exist_ok=True)
    image = args.out / f"{args.match_id}-passing-networks.png"
    page = args.out / f"{args.match_id}.md"
    plot.networks(summary, image, data.logo())
    page.write_text(report.render(summary, advice.build(summary, benchmarks.load()), image.name), encoding="utf-8")
    print(page)


if __name__ == "__main__":
    main()
