"""Passing network picture."""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

COLOURS = ("#1b3a8a", "#b3261e")


def networks(summary, path, logo, minimum=4):
    fig, axes = plt.subplots(1, len(summary), figsize=(16, 6.2))
    for ax, (team, stats), colour in zip(axes, summary.items(), COLOURS):
        network = stats["network"]
        ax.set(xlim=(0, 120), ylim=(80, 0), xticks=[], yticks=[], facecolor="#2f7d46")
        for x, y, w, h in ((0, 0, 120, 80), (0, 18, 18, 44), (102, 18, 18, 44)):
            ax.add_patch(Rectangle((x, y), w, h, fill=False, color="white", lw=1))
        ax.axvline(60, color="white", lw=1)
        positions = network["positions"]
        for (a, b), count in network["links"].items():
            if count >= minimum:
                ax.plot(*zip(positions[a], positions[b]), color="white", alpha=0.65, lw=count / 3)
        for name, (x, y) in positions.items():
            ax.scatter(x, y, s=network["involved"][name] * 8, color=colour, edgecolor="white", zorder=3)
            ax.text(x, y - 3.5, name.split()[-1], color="white", ha="center", fontsize=8, zorder=4)
        until = f"until minute {network['until']}" if network["until"] else "full match"
        ax.set_title(f"{team} ({until}), attacking to the right")
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    credit = fig.add_axes((0.83, 0.015, 0.15, 0.06))
    credit.imshow(plt.imread(logo))
    credit.axis("off")
    fig.text(0.825, 0.045, "Data:", ha="right", va="center", fontsize=11)
    fig.savefig(path, dpi=110)
    plt.close(fig)
