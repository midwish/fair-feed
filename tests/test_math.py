"""These tests use made-up numbers, so they run without the dataset."""

import os

import duckdb
import numpy as np
import pandas as pd

import analysis
import experiment
import model
from get_data import HERE


def make_people(seed, count=4000):
    """People differ a lot from each other, like in the real data."""
    random = np.random.default_rng(seed)
    views = random.integers(1, 40, count).astype(float)
    taste = random.beta(2, 4, count)
    long_views = random.binomial(views.astype(int), taste).astype(float)
    return random, views, long_views, taste


def test_person_scores_keep_the_overall_rate():
    random, views, long_views, taste = make_people(1)
    scores = experiment.person_scores(views, long_views)
    assert abs(scores.mean() - long_views.sum() / views.sum()) < 1e-12


def test_treating_views_as_independent_gives_too_many_false_alarms():
    random, views, long_views, taste = make_people(2)
    scores = experiment.person_scores(views, long_views)
    by_view = 0
    by_person = 0
    for repeat in range(400):
        in_b = random.random(len(views)) < 0.5
        by_view = by_view + (experiment.test_by_view(views, long_views, in_b) < 0.05)
        by_person = by_person + (experiment.test_by_person(scores, in_b) < 0.05)
    assert by_view / 400 > 0.15
    assert 0.02 < by_person / 400 < 0.08


def test_cuped_removes_noise_but_keeps_the_mean():
    random, views, long_views, taste = make_people(3)
    scores = experiment.person_scores(views, long_views)
    adjusted = experiment.remove_past(scores, taste)
    assert abs(adjusted.mean() - scores.mean()) < 1e-12
    assert adjusted.var() < scores.var()


def test_people_needed_matches_a_textbook_case():
    # 50% rate, find a 10% relative change (5 points): about 1,570 per group
    assert abs(experiment.people_needed(0.25, 0.5, 0.10) - 1570) <= 1


def test_bootstrap_range_contains_the_true_difference():
    random, views, long_views, taste = make_people(4)
    low, high = analysis.bootstrap_rates([long_views, long_views * 0.5], [views, views])
    true_difference = 0.5 * long_views.sum() / views.sum()
    assert low < true_difference < high


def test_rates_with_few_views_are_pulled_to_the_average():
    assert model.smooth_rate(1, 1, 0.2) < 0.25
    assert abs(model.smooth_rate(5000, 10000, 0.2) - 0.5) < 0.01


def test_cleaning_drops_copies_ads_empty_videos_and_other_tabs():
    columns = ["user_id", "video_id", "date", "hourmin", "time_ms", "is_click", "is_like", "is_follow", "is_hate",
               "is_profile_enter", "long_view", "play_time_ms", "duration_ms", "tab"]
    good = [1, 10, 20220422, 1200, 111, 1, 0, 0, 0, 0, 1, 50000, 20000, 1]
    ad = good.copy()
    ad[1] = 11
    no_length = good.copy()
    no_length[4] = 222
    no_length[12] = 0
    other_tab = good.copy()
    other_tab[4] = 333
    other_tab[13] = 0
    log = pd.DataFrame([good, good, ad, no_length, other_tab], columns=columns)
    videos = pd.DataFrame({"video_id": [10, 11], "video_type": ["NORMAL", "AD"]})

    connection = duckdb.connect()
    connection.execute("CREATE TABLE log_algorithm AS SELECT * FROM log")
    connection.execute("CREATE TABLE log_random AS SELECT * FROM log LIMIT 0")
    connection.execute("CREATE TABLE log_before AS SELECT * FROM log")
    connection.execute("CREATE TABLE videos AS SELECT * FROM videos")
    with open(os.path.join(HERE, "sql", "01_clean.sql"), encoding="utf-8") as file:
        connection.execute(file.read())
    rows = connection.execute("SELECT video_id, watch_seconds FROM views").fetchall()
    assert rows == [(10, 20.0)]  # one row, and 50 s of replays count as one 20 s play
    assert connection.execute("SELECT views_before FROM user_before").fetchall() == [(2,)]
