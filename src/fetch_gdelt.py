"""Download conflict news headlines from the GDELT DOC 2.0 API.

Run:  python src\\fetch_gdelt.py            (last 30 full days)
      python src\\fetch_gdelt.py --days 7   (quick test)

The API is free and needs no key, but it is strict about speed: too many
requests give "status 429" (too many requests). So this script:
- asks for each day in two 12-hour windows (max 250 headlines per request),
- waits 20 seconds between requests and much longer after a 429,
- saves every successful window in data/raw/windows/ and skips it next time.
If some windows are still empty at the end, just run the script again later:
it only asks for the missing ones.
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
WINDOW_DIR = RAW_DIR / "windows"

API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
QUERY = (
    "(protest OR riot OR clashes OR attack OR airstrike OR shelling OR bombing "
    "OR ceasefire OR troops OR sanctions) sourcelang:english"
)
MAX_RECORDS = 250                     # hard limit of the API
WINDOW_HOURS = 12                     # 2 windows per day
WAIT_SECONDS = 20                     # pause after every request
BACKOFF_429 = [30, 60, 120, 240]      # pauses after "too many requests"
HEADERS = {"User-Agent": "conflict-news-radar (student portfolio project)"}


def window_file(start: datetime) -> Path:
    return WINDOW_DIR / f"{start:%Y%m%d_%H}.json"


def fetch_window(start: datetime, end: datetime) -> list[dict]:
    """Ask GDELT for headlines between start and end (UTC)."""
    params = {
        "query": QUERY,
        "mode": "artlist",
        "format": "json",
        "maxrecords": MAX_RECORDS,
        "sort": "datedesc",
        "startdatetime": start.strftime("%Y%m%d%H%M%S"),
        "enddatetime": end.strftime("%Y%m%d%H%M%S"),
    }
    empty_answers = 0
    for attempt in range(1, len(BACKOFF_429) + 2):
        try:
            resp = requests.get(API_URL, params=params, headers=HEADERS, timeout=60)
            text = resp.text.strip()
            if resp.status_code == 200 and text.startswith("{"):
                articles = json.loads(text, strict=False).get("articles", [])
                if articles:
                    return articles
                empty_answers += 1
                print(f"   attempt {attempt}: empty answer")
                if empty_answers >= 2:
                    return []
                pause = 30
            elif resp.status_code == 429:
                pause = BACKOFF_429[min(attempt - 1, len(BACKOFF_429) - 1)]
                print(f"   attempt {attempt}: too many requests (429), waiting {pause} s")
            else:
                pause = 30
                print(f"   attempt {attempt}: status {resp.status_code}, answer: {text[:80]!r}")
        except (requests.RequestException, json.JSONDecodeError) as err:
            pause = 30
            print(f"   attempt {attempt}: {type(err).__name__}")
        if attempt <= len(BACKOFF_429):
            time.sleep(pause)
    return []


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=30, help="number of full days")
    args = parser.parse_args()

    end_all = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start_all = end_all - timedelta(days=args.days)
    windows = []
    t = start_all
    while t < end_all:
        windows.append((t, t + timedelta(hours=WINDOW_HOURS)))
        t += timedelta(hours=WINDOW_HOURS)

    WINDOW_DIR.mkdir(parents=True, exist_ok=True)
    todo = [w for w in windows if not window_file(w[0]).exists()]
    print(f"{len(windows)} windows, {len(windows) - len(todo)} already saved, "
          f"{len(todo)} to fetch (at least {len(todo) * WAIT_SECONDS / 60:.0f} minutes)")

    for i, (start, end) in enumerate(todo, start=1):
        articles = fetch_window(start, end)
        print(f"{i:>3}/{len(todo)}  {start:%Y-%m-%d %H:%M}  {len(articles):>3} headlines")
        if articles:
            window_file(start).write_text(json.dumps(articles), encoding="utf-8")
        time.sleep(WAIT_SECONDS)

    # Combine all saved windows of this period into one CSV.
    rows, empty, at_limit = [], [], 0
    for start, _ in windows:
        f = window_file(start)
        if not f.exists():
            empty.append(f"{start:%Y-%m-%d %H:%M}")
            continue
        articles = json.loads(f.read_text(encoding="utf-8"))
        at_limit += len(articles) >= MAX_RECORDS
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

    df = pd.DataFrame(rows)
    if df.empty:
        print("No headlines saved yet. Run the script again later.")
        return
    df["seen_date"] = pd.to_datetime(df["seen_date"], format="%Y%m%dT%H%M%SZ", utc=True, errors="coerce")
    out = RAW_DIR / f"gdelt_headlines_{start_all:%Y%m%d}_{end_all:%Y%m%d}.csv"
    df.to_csv(out, index=False, encoding="utf-8")

    print("\n--- Summary ---")
    print(f"Saved to: {out.relative_to(ROOT)}")
    print(f"Period (UTC): {start_all:%Y-%m-%d} to {end_all - timedelta(days=1):%Y-%m-%d}")
    print(f"Windows: {len(windows)}  (missing: {len(empty)}, hit the 250 limit: {at_limit})")
    if empty:
        print("Missing windows (run the script again later to fill them):", ", ".join(empty))
    print(f"Rows: {len(df)}")
    print(f"Unique URLs: {df['url'].nunique()}")
    print(f"Unique titles: {df['title'].nunique()}")
    print("Top 5 source countries (publisher's country, not the event's country):")
    print(df["source_country"].value_counts().head(5).to_string())


if __name__ == "__main__":
    main()
