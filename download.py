"""Step 1: FiveThirtyEight's pollster-ratings database of polls and results (raw_polls.csv, 1998-2023).

    ./venv/bin/python download.py    -> data/raw/raw_polls.csv (not committed)

It stays on FiveThirtyEight's GitHub after the site closed in 2025; it does not include 2024.
"""
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/fivethirtyeight/data/master/pollster-ratings/raw_polls.csv"
OUT = Path(__file__).parent / "data" / "raw" / "raw_polls.csv"

if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(urllib.request.urlopen(URL, timeout=120).read())
    print(OUT.stat().st_size // 1000, "KB")
