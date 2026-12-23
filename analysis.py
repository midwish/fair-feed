"""What does the algorithm's own data get wrong?

Compares videos the algorithm chose with videos shown at random to the same people.
"""

import numpy as np
from scipy.stats import spearmanr

from charts import draw_length_chart, draw_split_chart, draw_top_videos_chart
from common import percent, run_sql, save_results

REPEATS = 1000


def bootstrap_rates(tops, bottoms, seed=1):
    """95% range for a difference of two rates, by picking people again and again.

    tops and bottoms are lists of two arrays with one number per person.
    """
    random = np.random.default_rng(seed)
    people = len(tops[0])
    differences = []
    for repeat in range(REPEATS):
        # Pick the same number of people, with repeats.
        times_picked = np.bincount(random.integers(0, people, people), minlength=people)
        first = (tops[0] * times_picked).sum() / (bottoms[0] * times_picked).sum()
        second = (tops[1] * times_picked).sum() / (bottoms[1] * times_picked).sum()
        differences.append(first - second)
    low, high = np.percentile(differences, [2.5, 97.5])
    return float(low), float(high)


def compare_feeds():
    table = run_sql("03_by_user")
    algorithm_rate = table["algorithm_long"].sum() / table["algorithm_views"].sum()
    random_rate = table["random_long"].sum() / table["random_views"].sum()
    low, high = bootstrap_rates(
        [table["algorithm_long"].to_numpy(), table["random_long"].to_numpy()],
        [table["algorithm_views"].to_numpy(), table["random_views"].to_numpy()])
    print("People who saw both feeds:", format(len(table), ","))
    print("Long view rate, algorithm:", percent(algorithm_rate), " random:", percent(random_rate))
    print("Difference:", percent(algorithm_rate - random_rate), " 95% range:", percent(low), "to", percent(high))
    return {"people": len(table), "algorithm": float(algorithm_rate), "random": float(random_rate),
            "difference": float(algorithm_rate - random_rate), "low": low, "high": high}


def split_advantage():
    row = run_sql("04_better_videos_only").iloc[0]
    gap = row["algorithm_feed"] - row["random_feed"]
    from_videos = row["better_videos_only"] - row["random_feed"]
    share = from_videos / gap
    print("\nBetter videos explain", percent(share, 0), "of the advantage.")
    print("Showing them to the right people at the right time explains the other", percent(1 - share, 0))
    return {"random_feed": float(row["random_feed"]), "better_videos_only": float(row["better_videos_only"]),
            "algorithm_feed": float(row["algorithm_feed"]), "share_from_videos": float(share)}


def pick_top(table, column):
    """The best 10% of videos by one score."""
    how_many = len(table) // 10
    return table.nlargest(how_many, column)


def compare_rankings(min_views):
    table = run_sql("05_video_scores", {"min_views": min_views})
    agreement = spearmanr(table["algorithm_rate"], table["random_rate"]).statistic
    # Two halves of the random data never agree perfectly, because of luck.
    # That is the best score anyone could hope for here.
    best_possible = spearmanr(table["random_rate_half_a"], table["random_rate_half_b"]).statistic

    top_algorithm = pick_top(table, "algorithm_rate")
    top_random = pick_top(table, "random_rate_half_a")
    shared = len(set(top_algorithm["video_id"]) & set(pick_top(table, "random_rate")["video_id"]))

    # Choose with one half of the people, judge with the other half.
    result = {
        "min_views": min_views, "videos": len(table), "top_videos": len(top_algorithm),
        "rank_agreement": float(agreement), "rank_agreement_best_possible": float(best_possible),
        "shared_top_videos": shared / len(top_algorithm),
        "judged_all_videos": float(table["random_rate_half_b"].mean()),
        "judged_chosen_by_algorithm_log": float(top_algorithm["random_rate_half_b"].mean()),
        "judged_chosen_by_random_log": float(top_random["random_rate_half_b"].mean()),
    }
    print("\nVideos with at least", min_views, "algorithm views:", result["videos"])
    print("  Shared between the two top 10% lists:", percent(result["shared_top_videos"], 0))
    print("  New people's long view rate. All videos:", percent(result["judged_all_videos"]),
          " top by algorithm log:", percent(result["judged_chosen_by_algorithm_log"]),
          " top by random log:", percent(result["judged_chosen_by_random_log"]))
    return result


def compare_lengths():
    """How much better is each length than 18-30 second videos, in each feed?"""
    table = run_sql("06_video_length")
    lengths = sorted(table["length"].unique())
    rows = []
    for length in lengths:
        rows.append({"length": length[3:]})
    for feed in ["algorithm", "random"]:
        part = table[table["feed"] == feed]
        # One row per person, one column per length
        views = part.pivot(index="user_id", columns="length", values="views").fillna(0).to_numpy()
        long_views = part.pivot(index="user_id", columns="length", values="long_views").fillna(0).to_numpy()
        rates = long_views.sum(axis=0) / views.sum(axis=0)
        people = len(views)
        random = np.random.default_rng(2)
        repeats = []
        for repeat in range(REPEATS):
            times_picked = np.bincount(random.integers(0, people, people), minlength=people)
            new_rates = (times_picked @ long_views) / (times_picked @ views)
            repeats.append(new_rates / new_rates[0])
        low, high = np.percentile(repeats, [2.5, 97.5], axis=0)
        for i in range(len(rows)):
            rows[i][feed] = float(rates[i])
            rows[i][feed + "_vs_shortest"] = float(rates[i] / rates[0])
            rows[i][feed + "_low"] = float(low[i])
            rows[i][feed + "_high"] = float(high[i])
    print("\nLong view rate compared with 18-30 second videos")
    for row in rows:
        line = "  " + row["length"].ljust(12)
        for feed in ["algorithm", "random"]:
            line = line + "  " + feed + " " + percent(row[feed]) + " = " + format(row[feed + "_vs_shortest"], ".2f") + "x"
            line = line + " (" + format(row[feed + "_low"], ".2f") + " to " + format(row[feed + "_high"], ".2f") + ")"
        print(line)
    return rows


def cost_of_random(summary, share=0.01):
    """What the app gives up if a small share of the feed is random."""
    lost = share * (summary["algorithm"] - summary["random"]) / summary["algorithm"]
    print("\nMaking", percent(share, 0), "of the feed random would cost about",
          percent(lost, 2), "of all long views.")
    return {"share_random": share, "long_views_lost": float(lost)}


def main():
    print(run_sql("02_feed_summary").to_string(index=False), "\n")
    summary = compare_feeds()
    split = split_advantage()
    rankings = []
    for min_views in [30, 50, 100]:
        rankings.append(compare_rankings(min_views))
    lengths = compare_lengths()
    cost = cost_of_random(summary)
    save_results("analysis", {"feeds": summary, "advantage": split, "rankings": rankings,
                              "lengths": lengths, "cost": cost})
    draw_split_chart(split)
    draw_top_videos_chart(rankings[1])
    draw_length_chart(lengths)


if __name__ == "__main__":
    main()
