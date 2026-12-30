"""Team shape from the video of a match.

    python -m pitchlight.video match.mp4

One frame is read every few seconds. Close-ups, crowd shots and other views where
the pitch cannot be placed are dropped. Only what is on screen is measured.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

LENGTH, WIDTH = 105.0, 68.0
MODELS = Path(".cache/models")
SAVED = Path(".cache/video")
VERSION = 1  # raise it when the measurements change, so saved ones are redone
SUFFIXES = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}

FRAME_WIDTH = 1920
LEAST_GRASS = 0.25  # share of the picture
LEAST_MATCH = 0.75  # share of the drawn markings lying on white lines
LEAST_PLAYERS = 10
TALLEST_PLAYER = 0.16  # median height of players in a wide shot, share of the picture
LEAST_IN_TEAM = 6  # players needed to measure a team's shape
SIDE_WINDOW = 300  # seconds used to decide which way a team attacks


# ---------- pure calculations, no video needed ----------

def two_teams(colours, starts=12, rounds=20):
    """Split shirt colours into two groups; returns the two centres.

    Several starting pairs are tried, so an odd colour does not take a whole group.
    """
    colours = np.asarray(colours, float)
    random = np.random.default_rng(0)
    best, lowest = None, float("inf")
    for _ in range(starts):
        centres = colours[random.choice(len(colours), 2, replace=False)]
        for _ in range(rounds):
            group = nearest(colours, centres)
            centres = np.array([
                np.median(colours[group == g], axis=0) if (group == g).any() else centres[g] for g in (0, 1)
            ])
        cost = np.linalg.norm(colours - centres[nearest(colours, centres)], axis=1).sum()
        if cost < lowest:
            best, lowest = centres, cost
    return best


def nearest(colours, centres):
    return np.argmin(np.linalg.norm(np.asarray(colours, float)[:, None] - centres[None], axis=2), axis=1)


def attacking_right(frames):
    """For each frame, whether team 0 attacks towards x = 105.

    The team that stays deeper on the left defends the left goal. It is judged over
    several minutes, so it follows the change of ends at half-time.
    """
    times = np.array([f["time"] for f in frames])
    gaps = np.array([
        f["teams"][1][:, 0].mean() - f["teams"][0][:, 0].mean()
        if len(f["teams"][0]) and len(f["teams"][1]) else np.nan
        for f in frames
    ])
    result = []
    for now in times:
        near = gaps[np.abs(times - now) <= SIDE_WINDOW / 2]
        near = near[~np.isnan(near)]
        result.append(bool(len(near) == 0 or np.median(near) >= 0))
    return result


def orient(points, right):
    """Turn positions so that the team attacks towards x = 105, left side at y = 0."""
    points = np.asarray(points, float).reshape(-1, 2)
    return points if right else np.array([LENGTH, WIDTH]) - points


def shape(points):
    """Height, length and width of a team, already turned to attack towards x = 105.

    Length and width cover the middle 80% of players, so one stray player or one
    wrong detection does not change them much.
    """
    if len(points) < LEAST_IN_TEAM:
        return None
    low, high = np.percentile(points, [10, 90], axis=0)
    return {"height": points[:, 0].mean(), "length": high[0] - low[0], "width": high[1] - low[1]}


def play_zone(frame):
    """Where the play is: the ball, or the middle of the visible players without it."""
    if frame["ball"] is not None:
        return frame["ball"]
    everyone = np.vstack([t for t in frame["teams"] if len(t)])
    return everyone.mean(axis=0)


def summarise(frames, team, sides, start=0.0, end=float("inf")):
    """Average shape of a team, and where the play was, between two times."""
    shapes, zones = [], []
    for frame, zero_right in zip(frames, sides):
        if not start <= frame["time"] < end:
            continue
        right = zero_right if team == 0 else not zero_right
        found = shape(orient(frame["teams"][team], right))
        if found:
            shapes.append(found)
        zones.append(orient(play_zone(frame), right)[0])
    if not zones:
        return None
    zones = np.array(zones)
    result = {
        "frames": len(zones),
        "thirds": [float(((zones[:, 0] >= a) & (zones[:, 0] < b)).mean())
                   for a, b in ((-99, LENGTH / 3), (LENGTH / 3, 2 * LENGTH / 3), (2 * LENGTH / 3, 999))],
        "lanes": [float(((zones[:, 1] >= a) & (zones[:, 1] < b)).mean())
                  for a, b in ((-99, WIDTH / 3), (WIDTH / 3, 2 * WIDTH / 3), (2 * WIDTH / 3, 999))],
        "shape": None,
    }
    if shapes:
        result["shape"] = {key: float(np.median([s[key] for s in shapes])) for key in shapes[0]}
        result["shape_frames"] = len(shapes)
    return result


# ---------- reading the video ----------

def shirt_colour(image, box):
    """Median colour of the upper body, or None.

    Grass is removed by comparing with the ground beside the player, not by
    dropping every green, because some teams wear green.
    """
    import cv2

    x1, y1, x2, y2 = (int(v) for v in box)
    height, width = y2 - y1, x2 - x1
    torso = image[y1 + int(0.15 * height):y1 + int(0.5 * height), x1 + int(0.25 * width):x2 - int(0.25 * width)]
    around = [image[y1:y2, max(x1 - width, 0):max(x1 - 3, 0)], image[y1:y2, x2 + 3:x2 + width]]
    around = [part.reshape(-1, 3) for part in around if part.size]
    if torso.size == 0 or not around:
        return None
    pixels = cv2.cvtColor(torso, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(float)
    ground = np.median(cv2.cvtColor(np.vstack(around)[None], cv2.COLOR_BGR2LAB)[0], axis=0)
    pixels = pixels[np.linalg.norm(pixels - ground, axis=1) > 25]
    return np.median(pixels, axis=0) if len(pixels) >= 10 else None


def read_frame(image, player_model, pitch_model):
    """(measurements, None) for a usable wide shot, or (None, reason)."""
    import cv2

    from . import pitch

    scale = FRAME_WIDTH / image.shape[1]
    image = cv2.resize(image, None, fx=scale, fy=scale)
    if (pitch.grass(image) > 0).mean() < LEAST_GRASS:
        return None, "little grass"
    homography, match = pitch.calibrate(image, pitch_model)
    if homography is None or match < LEAST_MATCH:
        return None, "pitch not placed"

    result = player_model.predict(image, imgsz=960, conf=0.3, verbose=False)[0]
    boxes = result.boxes.xyxy.cpu().numpy()
    names = [player_model.names[int(c)] for c in result.boxes.cls]
    scores = result.boxes.conf.cpu().numpy()
    players = [i for i, name in enumerate(names) if name == "player"]
    if len(players) < LEAST_PLAYERS:
        return None, "few players"
    if np.median(boxes[players, 3] - boxes[players, 1]) > TALLEST_PLAYER * image.shape[0]:
        return None, "close-up"

    feet = pitch.to_pitch(homography, np.c_[(boxes[:, 0] + boxes[:, 2]) / 2, boxes[:, 3]])
    on_pitch = (feet > -2).all(axis=1) & (feet[:, 0] < LENGTH + 2) & (feet[:, 1] < WIDTH + 2)
    if on_pitch[players].mean() < 0.8:
        return None, "pitch not placed"
    kept, positions, colours = [], [], []
    for i in players:
        colour = shirt_colour(image, boxes[i]) if on_pitch[i] else None
        if colour is not None:
            kept.append(i)
            positions.append(feet[i])
            colours.append(colour)
    balls = [i for i, name in enumerate(names) if name == "ball" and on_pitch[i]]
    best = max(balls, key=lambda i: scores[i]) if balls else None
    keepers = [i for i, name in enumerate(names) if name == "goalkeeper" and on_pitch[i]]
    size = np.array([image.shape[1], image.shape[0]] * 2)  # boxes are given as shares of the picture
    return {
        "positions": np.array(positions),
        "colours": np.array(colours),
        "ball": None if best is None else feet[best],
        "match": match,
        "boxes": boxes[kept] / size,
        "ball_box": None if best is None else boxes[best] / size,
        "keepers": feet[keepers],
    }, None


def analyse(path, every, player_model, pitch_model):
    """Usable frames with players split into two teams, and counts of what was dropped."""
    import cv2

    video = cv2.VideoCapture(str(path))
    rate, total = video.get(cv2.CAP_PROP_FPS) or 25.0, int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    step = max(int(round(rate * every)), 1)
    frames, dropped, index, looked, began = [], {}, 0, 0, time.time()
    while video.grab():
        if index % step == 0:
            ok, image = video.retrieve()
            if ok:
                looked += 1
                found, reason = read_frame(image, player_model, pitch_model)
                if found:
                    frames.append({"time": index / rate, **found})
                else:
                    dropped[reason] = dropped.get(reason, 0) + 1
                if looked % 50 == 0 and total:
                    left = (time.time() - began) / looked * (total - index) / step
                    print(f"{index / total:.0%}, about {left / 60:.0f} min left", file=sys.stderr)
        index += 1
    video.release()
    if not frames:
        return [], None, looked, dropped
    centres = two_teams(np.vstack([f["colours"] for f in frames]))
    for frame in frames:
        group = nearest(frame["colours"], centres)
        frame["teams"] = [frame["positions"][group == g] for g in (0, 1)]
    return frames, centres, looked, dropped


def colour_code(centre):
    import cv2

    blue, green, red = cv2.cvtColor(np.uint8([[np.round(centre)]]), cv2.COLOR_LAB2BGR)[0, 0]
    return f"#{red:02x}{green:02x}{blue:02x}"


def load_models():
    try:
        from ultralytics import YOLO
    except ImportError:
        sys.exit("Install the video tools first: pip install -r requirements-video.txt")
    if not all((MODELS / name).exists() for name in ("players.pt", "pitch.pt")):
        sys.exit("Download the models first: python scripts/get_models.py")
    return YOLO(MODELS / "players.pt"), YOLO(MODELS / "pitch.pt")


def measure(path, every, models):
    """Like `analyse`, but each video is only processed once.

    `models` is a list filled on first use, so nothing is loaded for saved videos.
    """
    saved = SAVED / f"{path.stem}-{path.stat().st_size}-{every:g}s-v{VERSION}.json"
    if not saved.exists():
        if not models:
            models.extend(load_models())
        frames, centres, looked, dropped = analyse(path, every, *models)
        content = {
            "frames": [{
                "time": f["time"],
                "teams": [np.round(t, 1).tolist() for t in f["teams"]],
                "ball": None if f["ball"] is None else np.round(f["ball"], 1).tolist(),
            } for f in frames],
            "centres": None if centres is None else centres.tolist(),
            "looked": looked,
            "dropped": dropped,
        }
        SAVED.mkdir(parents=True, exist_ok=True)
        partial = saved.with_suffix(".part")
        partial.write_text(json.dumps(content), encoding="utf-8")
        partial.replace(saved)
    content = json.loads(saved.read_text(encoding="utf-8"))
    frames = [{
        "time": f["time"],
        "teams": [np.array(t, float).reshape(-1, 2) for t in f["teams"]],
        "ball": None if f["ball"] is None else np.array(f["ball"]),
    } for f in content["frames"]]
    centres = None if content["centres"] is None else np.array(content["centres"])
    return frames, centres, content["looked"], content["dropped"]


def find_videos(paths):
    files = []
    for path in paths:
        files += sorted(p for p in path.iterdir() if p.suffix.lower() in SUFFIXES) if path.is_dir() else [path]
    missing = [str(p) for p in files if not p.is_file()]
    if missing or not files:
        sys.exit(f"No video found: {', '.join(missing) or 'empty folder'}")
    return files


# ---------- report ----------

def picture(frames, sides, colours, path, note=""):
    """Where each team's players stood, both attacking to the right."""
    from . import plot

    teams = []
    for team in (0, 1):
        points = np.vstack([orient(f["teams"][team], s if team == 0 else not s) for f, s in zip(frames, sides)])
        block = summarise(frames, team, sides)["shape"]
        teams.append((f"Team {'AB'[team]}", colours[team], points, block and block["height"]))
    plot.presence(teams, path, note)


def standing_out(rows, what):
    """The table of what sets each team apart, for a `what` such as "match"."""
    lines = ["## What stands out", ""]
    if not rows:
        return lines + ["The two teams did not differ clearly.", ""]
    lines += [f"| Team | In this {what}, it... | If you play against it |", "|---|---|---|"]
    lines += [f"| {'AB'[team]} | {seen} | {advice} |" for team, seen, advice, _ in rows]
    return lines + ["", f"One {what} is a small sample: look for the same thing in others before relying on it.", ""]


def render(name, frames, sides, colours, looked, dropped, every, period, image_name, rows=(), story=()):
    share = len(frames) / looked
    lines = [
        f"# Video report: {name}",
        "",
        f"Team A wears {colours[0]}, team B wears {colours[1]} (average shirt colour).",
        "",
        f"{looked} frames read, one every {every:g} seconds; **{len(frames)} usable ({share:.0%})**.",
    ]
    if dropped:
        lines.append("Dropped: " + ", ".join(f"{count} {reason}" for reason, count in sorted(dropped.items())) + ".")
    lines += ["", *story, f"![Positions]({image_name})", "", *standing_out(rows, "match")]
    last = max(f["time"] for f in frames)
    spans = [("Whole video", 0, float("inf"))]
    if last > period:
        spans += [(f"{int(s // 60)}-{int((s + period) // 60)} min", s, s + period)
                  for s in np.arange(0, last, period)]
    for team in (0, 1):
        lines += [
            f"## Team {'AB'[team]}", "",
            "| Period | Height of the block | Length | Width | Play in own / middle / final third "
            "| Play on left / centre / right | Frames |",
            "|---|---|---|---|---|---|---|",
        ]
        for label, start, end in spans:
            s = summarise(frames, team, sides, start, end)
            if s is None:
                continue
            block = s["shape"]
            cells = [f"{block[k]:.0f} m" for k in ("height", "length", "width")] if block else ["n/a"] * 3
            lines.append(f"| {label} | " + " | ".join(cells) + " | "
                         + " / ".join(f"{v:.0%}" for v in s["thirds"]) + " | "
                         + " / ".join(f"{v:.0%}" for v in s["lanes"]) + f" | {s['frames']} |")
        lines.append("")
    lines += [
        "## How to read this",
        "",
        "- **Height**: average distance of the visible outfield players from their own goal.",
        "- **Length and width**: space covered by the middle 80% of the visible outfield players.",
        "- **Play**: where the ball was, or the middle of the visible players when it was not seen.",
        "",
        "Players off screen are missing, so the shapes are partial. Replays filmed from the main camera "
        "are not recognised and are counted as play. The direction of attack is deduced from which team "
        "stays deeper, which is unreliable on short clips. Periods follow the video clock, breaks included.",
        "",
    ]
    return "\n".join(lines)


def main():
    from . import narrate, video_scout

    parser = argparse.ArgumentParser(prog="pitchlight.video", description="Measure team shape from match video.")
    parser.add_argument("videos", nargs="+", type=Path, help="video files, or folders of videos")
    parser.add_argument("--every", type=float, default=2.0, help="seconds between two frames (default 2)")
    parser.add_argument("--period", type=float, default=15.0, help="minutes per row of the tables (default 15)")
    parser.add_argument("--out", type=Path, default=Path("reports"), help="output folder")
    narrate.add_option(parser)
    args = parser.parse_args()

    files, models = find_videos(args.videos), []
    args.out.mkdir(parents=True, exist_ok=True)
    for path in files:
        frames, centres, looked, dropped = measure(path, args.every, models)
        if len(frames) < 5:
            print(f"{path.name}: only {len(frames)} usable frames of {looked} {dropped}, no report", file=sys.stderr)
            continue
        sides, colours = attacking_right(frames), [colour_code(c) for c in centres]
        image, page = args.out / f"video-{path.stem}.png", args.out / f"video-{path.stem}.md"
        picture(frames, sides, colours, image)
        rows = video_scout.stands_out(frames, sides)
        story = narrate.section(video_scout.match_points(rows)) if args.narrate else []
        page.write_text(render(path.stem, frames, sides, colours, looked, dropped, args.every,
                               args.period * 60, image.name, rows, story), encoding="utf-8")
        print(page)


if __name__ == "__main__":
    main()
