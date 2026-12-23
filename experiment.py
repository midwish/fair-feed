"""Plans the A/B test that should come before any real change.

1. A/A test: split people into two groups that get the SAME feed, many times.
   A correct test should find a "difference" about 5% of the time. No more.
2. CUPED: use what people did before the test to remove noise.
3. Sample size: how many people are needed to see a small change?
"""

import numpy as np
from scipy.stats import norm

from common import percent, run_sql, save_results

REPEATS = 2000


def test_by_view(views, long_views, in_b):
    """The common mistake: treats every view as independent."""
    views_a = views[~in_b].sum()
    views_b = views[in_b].sum()
    rate_a = long_views[~in_b].sum() / views_a
    rate_b = long_views[in_b].sum() / views_b
    pooled = long_views.sum() / views.sum()
    error = np.sqrt(pooled * (1 - pooled) * (1 / views_a + 1 / views_b))
    return 2 * norm.sf(abs(rate_b - rate_a) / error)


def person_scores(views, long_views):
    """Turns a rate into one number per person (the delta method).

    The mean of these numbers behaves like the overall long view rate, but each
    person counts once, so views from the same person are not treated as separate.
    """
    rate = long_views.sum() / views.sum()
    return rate + (long_views - rate * views) / views.mean()


def test_by_person(scores, in_b):
    group_a = scores[~in_b]
    group_b = scores[in_b]
    error = np.sqrt(group_a.var(ddof=1) / len(group_a) + group_b.var(ddof=1) / len(group_b))
    return 2 * norm.sf(abs(group_b.mean() - group_a.mean()) / error)


def remove_past(scores, before):
    """CUPED: takes out the part of each score that past behavior already explains."""
    strength = np.cov(scores, before)[0, 1] / before.var(ddof=1)
    return scores - strength * (before - before.mean())


def people_needed(variance, rate, relative_change):
    """People per group for 80% power at a 5% false alarm rate."""
    change = rate * relative_change
    z = norm.ppf(0.975) + norm.ppf(0.80)
    return int(np.ceil(2 * variance * (z / change) ** 2))


def main():
    table = run_sql("07_user_metric")
    views = table["views"].to_numpy(dtype=float)
    long_views = table["long_views"].to_numpy(dtype=float)
    rate = long_views.sum() / views.sum()

    # Past long view rate. People with little history are pulled toward the average.
    average = table["long_views_before"].sum() / table["views_before"].sum()
    before = ((table["long_views_before"] + 10 * average) / (table["views_before"] + 10)).to_numpy()

    scores = person_scores(views, long_views)
    adjusted = remove_past(scores, before)
    noise_removed = 1 - adjusted.var(ddof=1) / scores.var(ddof=1)

    # A/A tests: nothing is different, so every "significant" result is a false alarm.
    random = np.random.default_rng(3)
    alarms = {"by view": 0, "by person": 0, "by person with CUPED": 0}
    for repeat in range(REPEATS):
        in_b = random.random(len(table)) < 0.5
        if test_by_view(views, long_views, in_b) < 0.05:
            alarms["by view"] = alarms["by view"] + 1
        if test_by_person(scores, in_b) < 0.05:
            alarms["by person"] = alarms["by person"] + 1
        if test_by_person(adjusted, in_b) < 0.05:
            alarms["by person with CUPED"] = alarms["by person with CUPED"] + 1

    print("People:", format(len(table), ","), " Long view rate:", percent(rate))
    print("\nFalse alarms in", REPEATS, "A/A tests (should be about 5%)")
    false_alarm_rates = {}
    for name in alarms:
        false_alarm_rates[name] = alarms[name] / REPEATS
        print(" ", name.ljust(22), percent(false_alarm_rates[name]))

    print("\nCUPED removes", percent(noise_removed, 0), "of the noise.")
    sizes = []
    for relative_change in [0.01, 0.02, 0.05]:
        size = {"relative_change": relative_change,
                "people_per_group": people_needed(scores.var(ddof=1), rate, relative_change),
                "people_per_group_cuped": people_needed(adjusted.var(ddof=1), rate, relative_change)}
        sizes.append(size)
        print("  To see a", percent(relative_change, 0), "relative change:",
              format(size["people_per_group"], ","), "people per group, or",
              format(size["people_per_group_cuped"], ","), "with CUPED")

    # Check the formula: plant a real change of a known size and see how often it is found.
    # The size is chosen so the formula says 80% for the number of people we have.
    z = norm.ppf(0.975) + norm.ppf(0.80)
    planted = z * np.sqrt(2 * adjusted.var(ddof=1) / (len(table) / 2)) / rate
    found = 0
    for repeat in range(REPEATS):
        in_b = random.random(len(table)) < 0.5
        changed = long_views.copy()
        # Some views that were not long become long.
        chance = planted * rate / (1 - rate)
        short_views = (views - long_views)[in_b].astype(int)
        changed[in_b] = changed[in_b] + random.binomial(short_views, chance)
        new_scores = remove_past(person_scores(views, changed), before)
        if test_by_person(new_scores, in_b) < 0.05:
            found = found + 1
    print("\nPlanted a", percent(planted), "change. The formula says it should be found 80% of the time.")
    print("It was found", percent(found / REPEATS), "of the time.")

    save_results("experiment", {
        "people": len(table), "rate": float(rate), "false_alarms": false_alarm_rates,
        "noise_removed_by_cuped": float(noise_removed), "sample_sizes": sizes,
        "planted_change": float(planted), "planted_change_found": found / REPEATS})


if __name__ == "__main__":
    main()
