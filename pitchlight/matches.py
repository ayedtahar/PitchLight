"""Find the numbers of competitions and matches.

    python -m pitchlight.matches                  every competition
    python -m pitchlight.matches 43 3             the matches of one competition
    python -m pitchlight.matches 43 3 Croatia     only the matches of one team
"""
import argparse
import sys
import urllib.error
from datetime import date

from . import data


def competitions(rows):
    lines = ["Numbers     Competition", ""]
    for row in sorted(rows, key=lambda r: (r["competition_name"], r["season_name"])):
        numbers = f"{row['competition_id']} {row['season_id']}"
        lines.append(f"{numbers:<11} {row['competition_name']} {row['season_name']}")
    return lines


def fixtures(rows, team=""):
    """One line per match, oldest first."""
    lines = []
    for row in sorted(rows, key=lambda r: (r["match_date"], r["match_id"])):
        home, away = row["home_team"]["home_team_name"], row["away_team"]["away_team_name"]
        if team.lower() in home.lower() or team.lower() in away.lower():
            day = date.fromisoformat(row["match_date"]).strftime("%d %b %Y")
            lines.append(f"{row['match_id']:<9} {day}   {home} {row['home_score']}-{row['away_score']} {away}")
    return lines


def main():
    parser = argparse.ArgumentParser(prog="pitchlight.matches", description="Find the number of a match.")
    parser.add_argument("competition_id", type=int, nargs="?", help="first number, for example 43 (FIFA World Cup)")
    parser.add_argument("season_id", type=int, nargs="?", help="second number, for example 3 (2018)")
    parser.add_argument("team", nargs="?", default="", help="show only the matches of this team")
    args = parser.parse_args()
    if args.competition_id is not None and args.season_id is None:
        parser.error("give two numbers, for example 43 3")

    try:
        if args.competition_id is None:
            lines = competitions(data.fetch("competitions.json", again=True))
            hint = "To see the matches of one of them: python -m pitchlight.matches 43 3"
        else:
            numbers = f"{args.competition_id} {args.season_id}"
            found = fixtures(data.fetch(f"matches/{numbers.replace(' ', '/')}.json", again=True), args.team)
            if not found:
                sys.exit(f'No match of "{args.team}" there. To see every match: python -m pitchlight.matches {numbers}')
            lines = ["Number    Date          Match", "", *found]
            hint = f"To analyse a match, use its number: python -m pitchlight {found[-1].split()[0]}"
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        sys.exit("No competition has these numbers. To see them all: python -m pitchlight.matches")
    except urllib.error.URLError as error:
        sys.exit(f"The list could not be downloaded. Check your internet connection ({error.reason}).")
    print("\n".join([*lines, "", hint, "Data provided by StatsBomb."]))


if __name__ == "__main__":
    main()
