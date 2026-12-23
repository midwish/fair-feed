"""Draws the three charts for the memo."""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from get_data import HERE

BLUE = "#257de0"
ORANGE = "#f47230"
GREY = "#b9bec4"
TEXT = "#191919"
MUTED = "#666666"

plt.rcParams.update({"font.size": 12, "text.color": TEXT, "axes.edgecolor": "#d9dce0",
                     "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": TEXT})


def finish(figure, axis, title, subtitle, filename):
    axis.spines[["top", "right"]].set_visible(False)
    figure.text(0.02, 0.955, title, fontsize=16, fontweight="bold", va="top")
    figure.text(0.02, 0.875, subtitle, fontsize=12, color=MUTED, va="top")
    figure.savefig(os.path.join(HERE, "charts", filename), dpi=160, facecolor="white")
    plt.close(figure)


def draw_bars(names, values, colors, title, subtitle, filename):
    figure, axis = plt.subplots(figsize=(9, 3.9))
    figure.subplots_adjust(left=0.36, right=0.94, top=0.74, bottom=0.06)
    positions = list(range(len(names)))
    axis.barh(positions, values, color=colors, height=0.5)
    axis.set_yticks(positions, names)
    axis.invert_yaxis()
    axis.set_xticks([])
    axis.spines["bottom"].set_visible(False)
    axis.tick_params(length=0)
    for i in positions:
        axis.text(values[i] + max(values) * 0.012, i, format(values[i] * 100, ".1f") + "%",
                  va="center", fontweight="bold")
    finish(figure, axis, title, subtitle, filename)


def draw_split_chart(split):
    share = format((1 - split["share_from_videos"]) * 100, ".0f")
    draw_bars(
        ["Random videos,\nrandom people", "Algorithm's videos,\nrandom people", "Algorithm's videos,\nalgorithm's audience"],
        [split["random_feed"], split["better_videos_only"], split["algorithm_feed"]], [GREY, GREY, BLUE],
        "Most of the algorithm's advantage is who sees a video, and when",
        "Share of views that became a long view. Who and when explains " + share + "% of the gap.", "advantage.png")


def draw_top_videos_chart(ranking):
    draw_bars(
        ["All videos", "Top 10% by the\nalgorithm's log", "Top 10% by\nrandom views"],
        [ranking["judged_all_videos"], ranking["judged_chosen_by_algorithm_log"], ranking["judged_chosen_by_random_log"]],
        [GREY, ORANGE, BLUE], "The algorithm's \"top\" videos are not the most widely liked",
        "Long view rate when the videos are shown to random people", "top_videos.png")


def draw_length_chart(rows):
    figure, axis = plt.subplots(figsize=(9, 4.6))
    figure.subplots_adjust(left=0.08, right=0.80, top=0.76, bottom=0.12)
    names = []
    for row in rows:
        names.append(row["length"])
    positions = list(range(len(names)))
    axis.axhline(100, color=MUTED, linewidth=1.2, linestyle=(0, (5, 3)))
    for feed, color, label, shift in [("algorithm", ORANGE, "Algorithm's log", -0.03), ("random", BLUE, "Random views", 0.03)]:
        values = []
        below = []
        above = []
        places = []
        for i in positions:
            value = rows[i][feed + "_vs_shortest"] * 100
            values.append(value)
            below.append(value - rows[i][feed + "_low"] * 100)
            above.append(rows[i][feed + "_high"] * 100 - value)
            places.append(i + shift)
        axis.errorbar(places, values, yerr=[below, above], color=color, linewidth=2, marker="o",
                      markersize=8, elinewidth=1.5, capsize=0)
        axis.text(positions[-1] + 0.12, values[-1], label, va="center")
    axis.set_xticks(positions, names)
    axis.set_ylim(80, 135)
    axis.grid(axis="y", color="#e8eaed", linewidth=1)
    axis.set_axisbelow(True)
    axis.tick_params(length=0)
    finish(figure, axis, "The algorithm's log exaggerates how well 1-2 minute videos do",
           "Long view rate compared with 18-30 second videos (= 100). Lines show the 95% range.", "video_length.png")
