"""Download and cache StatsBomb Open Data."""
import json
import urllib.request
from pathlib import Path

BASE_URL = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
CACHE = Path(".cache")
# StatsBomb's terms require their logo on any published analysis of their data.
LOGO_URL = (
    "https://raw.githubusercontent.com/statsbomb/open-data/master/img/"
    "SB%20-%20Icon%20Lockup%20-%20Colour%20positive.png"
)


def download(url, target):
    """Save `url` to `target` unless it is already there."""
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=60) as response:
            partial.write_bytes(response.read())
        partial.replace(target)
    return target


def fetch(path):
    """Return the parsed JSON file at `path`, downloading it only once."""
    return json.loads(download(f"{BASE_URL}/{path}", CACHE / path).read_text(encoding="utf-8"))


def logo():
    """Path to the StatsBomb logo."""
    return download(LOGO_URL, CACHE / "statsbomb-logo.png")


def events(match_id):
    """Events of a match, with players under the names they are known by."""
    match_id = int(match_id)
    nicknames = {
        player["player_name"]: player["player_nickname"]
        for team in fetch(f"lineups/{match_id}.json")
        for player in team["lineup"]
        if player.get("player_nickname")
    }
    return rename(fetch(f"events/{match_id}.json"), nicknames)


def rename(events, nicknames):
    for event in events:
        people = [event.get("player"), event.get("pass", {}).get("recipient")]
        people += [entry["player"] for entry in event.get("tactics", {}).get("lineup", [])]
        for person in filter(None, people):
            person["name"] = nicknames.get(person["name"], person["name"])
    return events
