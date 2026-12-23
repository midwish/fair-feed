"""Small helpers shared by the scripts."""

import json
import os

import duckdb

from get_data import DB_PATH, HERE


def run_sql(name, values=None):
    """Runs a query from the sql folder and returns a pandas table."""
    if not os.path.exists(DB_PATH):
        raise SystemExit("Run python get_data.py first.")
    with open(os.path.join(HERE, "sql", name + ".sql"), encoding="utf-8") as file:
        query = file.read()
    connection = duckdb.connect(DB_PATH, read_only=True)
    if values is None:
        table = connection.execute(query).df()
    else:
        table = connection.execute(query, values).df()
    connection.close()
    return table


def save_results(name, results):
    path = os.path.join(HERE, "results", name + ".json")
    with open(path, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)
    print("Saved results/" + name + ".json")


def percent(number, digits=1):
    return format(number * 100, "." + str(digits) + "f") + "%"
