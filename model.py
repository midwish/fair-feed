"""Does it matter which log a model learns from?

Trains the same model twice, once on the algorithm's log and once on random views,
then tests both on later days. Only uses things known before each view.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import log_loss, roc_auc_score

from common import percent, run_sql, save_results

LAST_TRAINING_DAY = 20220503  # train on Apr 22 to May 3, test on May 4 to May 8
CATEGORIES = ["user_active_degree", "upload_type"]


def smooth_rate(long_views, views, average):
    """A rate that is pulled toward the average when there are few views."""
    return (long_views + 20 * average) / (views + 20)


def make_features(table):
    user_average = table["user_long_before"].sum() / table["user_views_before"].sum()
    video_average = table["video_long_before"].sum() / table["video_views_before"].sum()
    features = pd.DataFrame({
        "video_seconds": table["video_seconds"], "hour": table["hour"],
        "register_days": table["register_days"], "follows": table["follow_user_num"], "fans": table["fans_user_num"],
        "user_views_before": table["user_views_before"], "video_views_before": table["video_views_before"],
        "user_rate_before": smooth_rate(table["user_long_before"], table["user_views_before"], user_average),
        "video_rate_before": smooth_rate(table["video_long_before"], table["video_views_before"], video_average),
    })
    for column in CATEGORIES:
        features[column] = table[column].astype("category")
    return features


def train(features, answers):
    model = HistGradientBoostingClassifier(
        max_iter=200, learning_rate=0.06, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.0,
        categorical_features=CATEGORIES, random_state=0)
    return model.fit(features, answers)


def main():
    table = run_sql("08_model_rows")
    features = make_features(table)
    answers = table["long_view"].to_numpy()
    is_random = (table["feed"] == "random").to_numpy()
    is_training = (table["date"] <= LAST_TRAINING_DAY).to_numpy()

    # Give both models the same number of rows, so neither has an advantage.
    algorithm_rows = np.where(is_training & ~is_random)[0]
    random_rows = np.where(is_training & is_random)[0]
    random = np.random.default_rng(4)
    random_rows = random.choice(random_rows, size=min(len(algorithm_rows), len(random_rows)), replace=False)

    models = {
        "algorithm log": train(features.iloc[algorithm_rows], answers[algorithm_rows]),
        "random views": train(features.iloc[random_rows], answers[random_rows]),
    }
    print("Training rows for each model:", format(len(random_rows), ","))

    results = []
    for test_feed, feed_rows in [("random views", is_random), ("algorithm feed", ~is_random)]:
        test_rows = np.where(~is_training & feed_rows)[0]
        actual = answers[test_rows].mean()
        print("\nTested on", test_feed, "(" + format(len(test_rows), ",") + " views, actual long view rate", percent(actual) + ")")
        for name in models:
            chances = models[name].predict_proba(features.iloc[test_rows])[:, 1]
            row = {"tested_on": test_feed, "trained_on": name, "views": len(test_rows), "actual_rate": float(actual),
                   "auc": float(roc_auc_score(answers[test_rows], chances)),
                   "log_loss": float(log_loss(answers[test_rows], chances)), "predicted_rate": float(chances.mean())}
            results.append(row)
            print("  trained on", name.ljust(14), "AUC", format(row["auc"], ".3f"),
                  " predicted rate", percent(row["predicted_rate"]), " log loss", format(row["log_loss"], ".3f"))
    save_results("model", results)


if __name__ == "__main__":
    main()
