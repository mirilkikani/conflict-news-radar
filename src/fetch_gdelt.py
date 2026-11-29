"""Day 2: download conflict news headlines from the GDELT DOC 2.0 API.

Run:  python src\\fetch_gdelt.py            (last 30 full days)
      python src\\fetch_gdelt.py --days 7   (quick test)

The API is free and needs no key. It returns at most 250 articles per
request, so we ask for each day in two 12-hour windows.
"""
import argparse
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"

API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
QUERY = (
    "(protest OR riot OR clashes OR attack OR airstrike OR shelling OR bombing "
    "OR ceasefire OR troops OR sanctions) sourcelang:english"
)
MAX_RECORDS = 250          # hard limit of the API
WINDOW_HOURS = 12          # 2 windows per day
WAIT_SECONDS = 8           # GDELT asks for about 1 request every 5 seconds
MAX_ATTEMPTS = 4           # retries for errors and empty answers
HEADERS = {"User-Agent": "conflict-news-radar (student portfolio project)"}


def fetch_window(start: datetime, end: datetime) -> list[dict]:
    """Ask GDELT for headlines between start and end (UTC).

    An empty answer for a 12-hour window of world news almost always means GDELT
    was busy, so empty answers are retried too, with a longer wait each time.
    """
    params = {
        "query": QUERY,
        "mode": "artlist",
        "format": "json",
        "maxrecords": MAX_RECORDS,
        "sort": "datedesc",
        "startdatetime": start.strftime("%Y%m%d%H%M%S"),
        "enddatetime": end.strftime("%Y%m%d%H%M%S"),
    }
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=60)
            text = resp.text.strip()
            if resp.status_code == 200 and text.startswith("{"):
                articles = json.loads(text, strict=False).get("articles", [])
                if articles:
                    return articles
                print(f"   attempt {attempt}: empty answer")
            else:
                print(f"   attempt {attempt}: status {resp.status_code}, answer: {text[:80]!r}")
        except (requests.RequestException, json.JSONDecodeError) as err:
            print(f"   attempt {attempt}: {err}")
        if attempt < MAX_ATTEMPTS:
            time.sleep(15 * attempt)   # wait 15 s, 30 s, 45 s
    print("   still empty after all attempts")
    return []


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30, help="number of full days to fetch")
    args = parser.parse_args()

    # Only full days: stop at today 00:00 UTC.
    end_all = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start_all = end_all - timedelta(days=args.days)

    windows = []
    t = start_all
    while t < end_all:
        windows.append((t, t + timedelta(hours=WINDOW_HOURS)))
        t += timedelta(hours=WINDOW_HOURS)

    minutes = len(windows) * (WAIT_SECONDS + 2) / 60
    print(f"Fetching {args.days} days in {len(windows)} requests (about {minutes:.0f} minutes)")

    rows, windows_at_limit, empty_windows = [], 0, []
    for i, (start, end) in enumerate(windows, start=1):
        articles = fetch_window(start, end)
        print(f"{i:>3}/{len(windows)}  {start:%Y-%m-%d %H:%M}  {len(articles):>3} headlines")
        if len(articles) >= MAX_RECORDS:
            windows_at_limit += 1
        if not articles:
            empty_windows.append(f"{start:%Y-%m-%d %H:%M}")
        for a in articles:
            rows.append({
                "title": a.get("title"),
                "url": a.get("url"),
                "domain": a.get("domain"),
                "language": a.get("language"),
                "source_country": a.get("sourcecountry"),
                "seen_date": a.get("seendate"),
                "window_start": start.isoformat(),
            })
        time.sleep(WAIT_SECONDS)

    df = pd.DataFrame(rows)
    if df.empty:
        print("No headlines downloaded. Check your internet connection and try again.")
        return
    df["seen_date"] = pd.to_datetime(df["seen_date"], format="%Y%m%dT%H%M%SZ", utc=True, errors="coerce")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = RAW_DIR / f"gdelt_headlines_{start_all:%Y%m%d}_{end_all:%Y%m%d}.csv"
    df.to_csv(out, index=False, encoding="utf-8")

    print("\n--- Summary ---")
    print(f"Saved to: {out.relative_to(ROOT)}")
    print(f"Period (UTC): {start_all:%Y-%m-%d} to {end_all - timedelta(days=1):%Y-%m-%d}")
    print(f"Windows: {len(windows)}  (still empty: {len(empty_windows)}, hit the 250 limit: {windows_at_limit})")
    if empty_windows:
        print("Empty windows:", ", ".join(empty_windows))
    print(f"Rows: {len(df)}")
    print(f"Unique URLs: {df['url'].nunique()}")
    print(f"Unique titles: {df['title'].nunique()}")
    print("Top 5 source countries (publisher's country, not the event's country):")
    print(df["source_country"].value_counts().head(5).to_string())


if __name__ == "__main__":
    main()
