"""Downloads KuaiRand-Pure (47 MB) and loads it into a DuckDB file.

KuaiRand is real data from Kuaishou, a short-video app like TikTok.
Source: https://zenodo.org/records/10439422  License: CC BY-SA 4.0
"""

import hashlib
import os
import tarfile
import urllib.request

import duckdb

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
DB_PATH = os.path.join(DATA_DIR, "kuairand.duckdb")
URL = "https://zenodo.org/api/records/10439422/files/KuaiRand-Pure.tar.gz/content"
MD5 = "0820331067a3784d9691136f772b35a7"

TABLES = {
    "log_before": "log_standard_4_08_to_4_21_pure.csv",   # algorithm picks, two weeks before
    "log_algorithm": "log_standard_4_22_to_5_08_pure.csv",  # algorithm picks
    "log_random": "log_random_4_22_to_5_08_pure.csv",     # random picks, same dates
    "users": "user_features_pure.csv",
    "videos": "video_features_basic_pure.csv",
}


def download():
    os.makedirs(DATA_DIR, exist_ok=True)
    archive = os.path.join(DATA_DIR, "KuaiRand-Pure.tar.gz")
    if not os.path.exists(archive):
        print("Downloading 47 MB...")
        urllib.request.urlretrieve(URL, archive)
    with open(archive, "rb") as file:
        found = hashlib.md5(file.read()).hexdigest()
    if found != MD5:
        raise SystemExit("The download is damaged. Delete data/KuaiRand-Pure.tar.gz and try again.")
    with tarfile.open(archive) as tar:
        tar.extractall(DATA_DIR, filter="data")


def load():
    connection = duckdb.connect(DB_PATH)
    for table, filename in TABLES.items():
        path = os.path.join(DATA_DIR, "KuaiRand-Pure", "data", filename)
        connection.execute("CREATE OR REPLACE TABLE " + table + " AS SELECT * FROM read_csv_auto(?)", [path])
        rows = connection.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
        print(table.ljust(15), format(rows, ","), "rows")
    with open(os.path.join(HERE, "sql", "01_clean.sql"), encoding="utf-8") as file:
        connection.execute(file.read())
    connection.close()


if __name__ == "__main__":
    download()
    load()
    print("Next: python analysis.py")
