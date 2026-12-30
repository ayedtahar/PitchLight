"""A passage of a match with a radar: every player seen from above.

    python -m pitchlight.radar match.mp4 --start 12:30 --seconds 10

Makes a video with the players marked in the picture, and their positions below. A short
page beside it says what set each team apart, with advice.
"""
import argparse
import io
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from . import video

WIDTH = 1280  # of the finished video
PANEL = 420  # height of the part below the picture
RADAR = 590  # width of the radar
KEEPER, BALL = "#8d9a94", "#ffd640"
NEAR = 3.0  # metres a player can move between two frames
MEMORY = 0.4  # seconds a player stays on the radar when missed


def seconds(text):
    """'95', '12:30' or '1:02:30' as seconds."""
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    if total < 0:
        raise ValueError(text)
    return total


def follow(dots, points, now):
    """Positions of a team, steadied from one frame to the next.

    `dots` is a list of (x, y, last time seen). Each new point moves the closest dot
    half-way; a dot that nobody matches stays for a moment, then goes.
    """
    left, result = [np.asarray(p, float) for p in points], []
    pairs = sorted(
        (float(np.hypot(p[0] - x, p[1] - y)), d, i)
        for d, (x, y, _) in enumerate(dots) for i, p in enumerate(left)
    )
    used_dots, used_points = set(), set()
    for gap, d, i in pairs:
        if gap <= NEAR and d not in used_dots and i not in used_points:
            used_dots.add(d)
            used_points.add(i)
            result.append((*((np.array(dots[d][:2]) + left[i]) / 2), now))
    result += [dot for d, dot in enumerate(dots) if d not in used_dots and now - dot[2] <= MEMORY]
    return result + [(*p, now) for i, p in enumerate(left) if i not in used_points]


def own_rate(path):
    """Pictures per second in the file."""
    import cv2

    capture = cv2.VideoCapture(str(path))
    rate = capture.get(cv2.CAP_PROP_FPS) or 25.0
    capture.release()
    return rate


def read(path, start, length, fps, player_model, pitch_model):
    """Yield (time, picture, measurements or None, reason) for each picture of the passage."""
    import cv2

    capture = cv2.VideoCapture(str(path))
    rate = capture.get(cv2.CAP_PROP_FPS) or 25.0
    capture.set(cv2.CAP_PROP_POS_FRAMES, int(start * rate))
    wanted = 0
    for index in range(int(length * rate)):
        if not capture.grab():
            break
        if index / rate + 1e-6 < wanted / fps:
            continue
        ok, image = capture.retrieve()
        if not ok:
            break
        wanted += 1
        found, reason = video.read_frame(image, player_model, pitch_model) if player_model else (None, None)
        yield index / rate, image, found, reason
    capture.release()


class Board:
    """Draws the finished pictures."""

    def __init__(self, shirts, picture_height):
        import matplotlib.font_manager as fonts
        from PIL import Image, ImageFont

        from . import plot

        self.shirts, self.height, self.plot = shirts, picture_height, plot
        self.fonts = {
            size: ImageFont.truetype(fonts.findfont(fonts.FontProperties(family="DejaVu Sans", weight=weight)), size)
            for size, weight in ((24, "bold"), (19, "normal"))
        }
        length, width = plot.METRES[:2]
        self.unit = RADAR / (length + 3)
        size = (RADAR / 100, self.unit * (width + 3) / 100)
        figure = plot.plt.figure(figsize=size, dpi=100, facecolor=plot.SURFACE)
        plot.draw_pitch(figure.add_axes((0, 0, 1, 1)), plot.METRES)
        file = io.BytesIO()
        figure.savefig(file, facecolor=plot.SURFACE)
        plot.plt.close(figure)
        self.pitch = Image.open(file).convert("RGB")
        self.corner = ((WIDTH - RADAR) // 2, picture_height + (PANEL - self.pitch.height) // 2)

    def dot(self, draw, place, colour, radius):
        x = self.corner[0] + (place[0] + 1.5) * self.unit
        y = self.corner[1] + (place[1] + 1.5) * self.unit
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=colour, outline=self.plot.INK)

    def draw(self, image, found, groups, teams, reason):
        """`groups` gives the team of each box in the picture, `teams` the dots of the radar."""
        import cv2
        from PIL import Image, ImageDraw

        small = cv2.resize(image, (WIDTH, self.height), interpolation=cv2.INTER_AREA)
        page = Image.new("RGB", (WIDTH, self.height + PANEL), self.plot.SURFACE)
        page.paste(Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), (0, 0))
        page.paste(self.pitch, self.corner)
        draw = ImageDraw.Draw(page)
        scale = np.array([WIDTH, self.height] * 2)
        if found:
            for box, group in zip(found["boxes"], groups):
                x1, y1, x2, y2 = box * scale + (-4, -4, 4, 4)
                draw.rounded_rectangle((x1 - 1, y1 - 1, x2 + 1, y2 + 1), 5, outline=self.plot.INK)
                draw.rounded_rectangle((x1, y1, x2, y2), 4, outline=self.shirts[group], width=2)
            if found["ball_box"] is not None:
                x1, y1, x2, _ = found["ball_box"] * scale
                middle = (x1 + x2) / 2
                draw.polygon([(middle - 7, y1 - 16), (middle + 7, y1 - 16), (middle, y1 - 5)], fill=BALL)
            for place in found["keepers"]:
                self.dot(draw, place, KEEPER, 7)
            for dots, shirt in zip(teams, self.shirts):
                for dot in dots:
                    self.dot(draw, dot, shirt, 7)
            if found["ball"] is not None:
                self.dot(draw, found["ball"], BALL, 4)

        left, top = 32, self.corner[1] + 4
        draw.text((left, top), "PitchLight radar", font=self.fonts[24], fill=self.plot.INK)
        for row, (colour, label) in enumerate((
            (self.shirts[0], "Team A"), (self.shirts[1], "Team B"), (KEEPER, "Goalkeeper"), (BALL, "Ball, when seen"),
        )):
            y = top + 52 + row * 34
            draw.ellipse((left, y + 4, left + 15, y + 19), fill=colour, outline=self.plot.INK)
            draw.text((left + 28, y), label, font=self.fonts[19], fill=self.plot.INK)
        right = self.corner[0] + RADAR + 32
        note = "Only players on\nscreen are shown." if found else f"This view is not\nanalysed:\n{reason}."
        draw.text((right, top + 52), note, font=self.fonts[19], fill=self.plot.SOFT_INK, spacing=8)
        return page


def write(pages, path, fps, size):
    """Save pictures as a video that phones and browsers can play."""
    import imageio_ffmpeg

    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{size[0]}x{size[1]}", "-r", f"{fps:g}", "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "20", "-movflags", "+faststart", str(path)]
    process = subprocess.Popen(command, stdin=subprocess.PIPE)
    for page in pages:
        process.stdin.write(page.tobytes())
    process.stdin.close()
    if process.wait():
        sys.exit("The video could not be written.")


def render(name, colours, start, length, goes_right, rows, story=()):
    """The page that goes with the video."""
    clock = f"{int(start // 60)}:{int(start % 60):02d}"
    return "\n".join([
        f"# Passage of {name}, {length:g} seconds from {clock}", "",
        f"Team A wears {colours[0]}, team B wears {colours[1]} (average shirt colour).", "",
        *story, *video.standing_out(rows, "passage"),
        f"This supposes that team A attacks towards the {'right' if goes_right else 'left'} of the radar. PitchLight "
        "guesses it from the positions. If the video shows otherwise, ignore everything except the length and "
        "width of the teams. Only players on screen are counted.", "",
    ])


def main():
    from . import narrate, video_scout

    parser = argparse.ArgumentParser(prog="pitchlight.radar", description="A passage of a match with a radar.")
    parser.add_argument("video", type=Path)
    parser.add_argument("--start", type=seconds, default=0.0, help="where to start, for example 12:30 (default 0)")
    parser.add_argument("--seconds", type=float, default=10.0, help="length of the passage (default 10)")
    parser.add_argument("--fps", type=float, default=10.0, help="pictures analysed per second (default 10)")
    parser.add_argument("--out", type=Path, default=Path("reports"), help="output folder")
    narrate.add_option(parser)
    args = parser.parse_args()
    if args.seconds <= 0 or args.fps <= 0:
        sys.exit("--seconds and --fps must be above 0.")
    path = video.find_videos([args.video])[0]
    fps = min(args.fps, own_rate(path))  # more would speed the result up
    models = video.load_models()

    # first reading: find the players; shirt colours are only known at the end
    results, began, expected = [], time.time(), max(int(args.seconds * fps), 1)
    picture_height = None
    for moment, image, found, reason in read(path, args.start, args.seconds, fps, *models):
        picture_height = picture_height or int(WIDTH * image.shape[0] / image.shape[1]) // 2 * 2
        results.append((moment, found, reason))
        if len(results) % 10 == 0:
            left = (time.time() - began) / len(results) * (expected - len(results))
            print(f"{len(results)} of about {expected} pictures, about {max(left, 0) / 60:.0f} min left",
                  file=sys.stderr)
    usable = [found for _, found, _ in results if found]
    if not results:
        sys.exit("Nothing to read there: is --start after the end of the video?")
    if not usable:
        sys.exit("No usable picture in this passage: close-ups, or a camera that is not beside the pitch.")

    centres = video.two_teams(np.vstack([found["colours"] for found in usable]))
    board = Board([video.colour_code(c) for c in centres], picture_height)

    def pages():  # second reading: draw
        teams = [[], []]
        again = read(path, args.start, args.seconds, fps, None, None)
        for (moment, image, _, _), (_, found, reason) in zip(again, results):
            groups = video.nearest(found["colours"], centres) if found else []
            if found:
                teams = [follow(teams[g], found["positions"][groups == g], moment) for g in (0, 1)]
            else:
                teams = [[], []]
            yield board.draw(image, found, groups, teams, reason)

    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / f"radar-{path.stem}.mp4"
    write(pages(), target, fps, (WIDTH, picture_height + PANEL))
    print(f"{len(usable)} of {len(results)} pictures analysed", file=sys.stderr)

    frames = [{"time": moment, "ball": found["ball"],
               "teams": [found["positions"][video.nearest(found["colours"], centres) == g] for g in (0, 1)]}
              for moment, found, _ in results if found]
    sides = video.attacking_right(frames)
    rows = video_scout.stands_out(frames, sides)
    story = narrate.section(video_scout.match_points(rows, "In one passage")) if args.narrate else []
    page = target.with_suffix(".md")
    page.write_text(render(path.stem, board.shirts, args.start, args.seconds, sides[0], rows, story), encoding="utf-8")
    print(target)
    print(page)


if __name__ == "__main__":
    main()
