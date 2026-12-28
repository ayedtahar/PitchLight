"""Pictures: passing networks and where a team stands on the pitch."""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import patheffects  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Rectangle  # noqa: E402

SURFACE, GROUND, LINE = "#0b1210", "#101a17", "#3c4f48"
INK, SOFT_INK = "#f2f5f3", "#a3b3ac"
COLOURS = ("#3987e5", "#e66767")  # checked for colour-blind readers on GROUND
HEAT = LinearSegmentedColormap.from_list("heat", [GROUND, "#12402f", "#1a7a55", "#35c088", "#c9f7df"])

HALO = [patheffects.withStroke(linewidth=3, foreground=GROUND)]  # keeps names readable over lines

# length, width, box, box width, small box, small box width, penalty spot, circle
YARDS = (120, 80, 18, 44, 6, 20, 12, 10)
METRES = (105, 68, 16.5, 40.32, 5.5, 18.32, 11, 9.15)


def draw_pitch(ax, size):
    length, width, box, box_width, small, small_width, spot, circle = size
    middle, style = width / 2, {"fill": False, "color": LINE, "lw": 1.2, "zorder": 2}
    ax.set(xlim=(-1.5, length + 1.5), ylim=(width + 1.5, -1.5), xticks=[], yticks=[], aspect="equal")
    ax.set_facecolor(SURFACE)
    ax.spines[:].set_visible(False)
    ax.add_patch(Rectangle((0, 0), length, width, color=GROUND, zorder=0))
    ax.add_patch(Rectangle((0, 0), length, width, **style))
    ax.plot((length / 2, length / 2), (0, width), color=LINE, lw=1.2, zorder=2)
    ax.add_patch(Circle((length / 2, middle), circle, **style))
    for goal, side in ((0, 1), (length, -1)):
        for depth, across in ((box, box_width), (small, small_width)):
            ax.add_patch(Rectangle((min(goal, goal + side * depth), middle - across / 2), depth, across, **style))
        ax.scatter(goal + side * spot, middle, s=6, color=LINE, zorder=2)
        reach = np.degrees(np.arccos((box - spot) / circle))
        start = -reach if side == 1 else 180 - reach
        ax.add_patch(Arc((goal + side * spot, middle), 2 * circle, 2 * circle, theta1=start,
                         theta2=start + 2 * reach, color=LINE, lw=1.2, zorder=2))


def heading(ax, colour, title, detail):
    """A title with a dot in the team's colour."""
    ax.scatter(0.012, 1.075, s=90, color=colour, edgecolor=SOFT_INK, lw=0.6, transform=ax.transAxes, clip_on=False)
    ax.text(0.032, 1.075, title, transform=ax.transAxes, color=INK, fontsize=16, weight="bold", va="center")
    ax.text(0.988, 1.075, detail, transform=ax.transAxes, color=SOFT_INK, fontsize=11, ha="right", va="center")


def overlap(a, b):
    """Shared area of two boxes (left, top, right, bottom)."""
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def place_labels(spots, lines=()):
    """Where to write each name: beside its circle, away from other circles, names and lines.

    `spots` maps a name to (x, y, radius, width of the text); `lines` is a list of
    (start, end, thickness). Returns the text centres.
    """
    tall = 2.6
    taken = [(x - r, y - r, x + r, y + r) for x, y, r, _ in spots.values()]
    dots = [(x, y, thick) for start, end, thick in lines
            for x, y in np.linspace(start, end, max(int(np.hypot(*np.subtract(end, start))), 2))]
    result = {}
    for name, (x, y, r, wide) in sorted(spots.items(), key=lambda item: -item[1][2]):
        side, above = r + wide / 2 + 0.8, r + tall / 2 + 0.6
        choices = [(x, y - above), (x, y + above), (x + side, y), (x - side, y),
                   (x + side, y - r), (x - side, y - r), (x + side, y + r), (x - side, y + r)]
        boxes = [(cx - wide / 2, cy - tall / 2, cx + wide / 2, cy + tall / 2) for cx, cy in choices]
        cost = [3 * sum(overlap(box, other) for other in taken)
                + sum(thick for px, py, thick in dots if box[0] < px < box[2] and box[1] < py < box[3])
                + 50 * (box[0] < 0 or box[2] > 120 or box[1] < 0 or box[3] > 80) for box in boxes]
        best = cost.index(min(cost))
        result[name] = choices[best]
        taken.append(boxes[best])
    return result


def networks(summary, path, logo, minimum=4):
    fig, axes = plt.subplots(1, len(summary), figsize=(16, 6.7), facecolor=SURFACE)
    fig.subplots_adjust(left=0.012, right=0.988, top=0.88, bottom=0.1, wspace=0.03)
    for ax, (team, stats), colour in zip(axes, summary.items(), COLOURS):
        network = stats["network"]
        draw_pitch(ax, YARDS)
        positions = network["positions"]
        spots, lines = {}, []
        most = max(network["links"].values(), default=1)
        for (a, b), count in sorted(network["links"].items(), key=lambda link: link[1]):
            if count >= minimum:
                lines.append((positions[a], positions[b], count / 6))
                ax.plot(*zip(positions[a], positions[b]), color=colour, alpha=0.3 + 0.55 * count / most,
                        lw=count / 2.6, solid_capstyle="round", zorder=3)
        for name, (x, y) in positions.items():
            area = 40 + network["involved"][name] * 8
            ax.scatter(x, y, s=area, color=colour, edgecolor=GROUND, lw=2, zorder=4)
            ax.scatter(x, y, s=area * 0.12, color=INK, zorder=5)
            short = name.split()[-1]
            spots[name] = (x, y, area ** 0.5 * 0.113, len(short) * 1.35)
        for name, (x, y) in place_labels(spots, lines).items():
            ax.text(x, y, name.split()[-1], color=INK, ha="center", va="center", fontsize=10.5,
                    path_effects=HALO, zorder=6)
        until = f"until minute {network['until']}" if network["until"] else "full match"
        heading(ax, colour, team, f"passes {until}, attacking to the right")
    fig.text(0.02, 0.05, f"Line: at least {minimum} completed passes between two players, thicker means more.   "
             "Circle: average position, bigger means more passes.", color=SOFT_INK, fontsize=11, va="center")
    # the logo keeps its own colours, on white
    credit = fig.add_axes((0.862, 0.015, 0.12, 0.07))
    credit.axis("off")
    credit.add_patch(FancyBboxPatch((0.03, 0.03), 0.94, 0.94, boxstyle="round,pad=0,rounding_size=0.06",
                                    color="white", transform=credit.transAxes))
    image = credit.inset_axes((0.08, 0.12, 0.84, 0.76))
    image.imshow(plt.imread(logo))
    image.axis("off")
    fig.text(0.857, 0.05, "Data:", color=SOFT_INK, ha="right", va="center", fontsize=11)
    fig.savefig(path, dpi=125, facecolor=SURFACE)
    plt.close(fig)


def presence(teams, path, note=""):
    """Where players stood. `teams` lists (title, shirt colour, positions in metres, height or None)."""
    from scipy.ndimage import gaussian_filter

    fig, axes = plt.subplots(1, len(teams), figsize=(16, 6.4), facecolor=SURFACE)
    fig.subplots_adjust(left=0.012, right=0.988, top=0.88, bottom=0.1, wspace=0.03)
    for ax, (title, colour, points, height) in zip(axes, teams):
        draw_pitch(ax, METRES)
        counts, _, _ = np.histogram2d(points[:, 1], points[:, 0], bins=(68, 105), range=((0, 68), (0, 105)))
        ax.imshow(gaussian_filter(counts, 3), extent=(0, 105, 68, 0), cmap=HEAT, interpolation="bicubic", zorder=1)
        if height is not None:
            ax.plot((height, height), (0, 68), color=INK, lw=1.6, ls=(0, (4, 3)), zorder=3)
            near_right = height > 75
            ax.text(height + (-1.2 if near_right else 1.2), 65, f"height of the block: {height:.0f} m", color=INK,
                    fontsize=11, ha="right" if near_right else "left", va="center", path_effects=HALO, zorder=4)
        heading(ax, colour, title, "attacking to the right")
    fig.text(0.02, 0.05, "Brighter: players were seen there more often. Only players on screen are counted."
             + (f"   {note}" if note else ""), color=SOFT_INK, fontsize=11, va="center")
    fig.savefig(path, dpi=125, facecolor=SURFACE)
    plt.close(fig)
