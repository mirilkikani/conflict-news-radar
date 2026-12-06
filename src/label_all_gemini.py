"""Day 9 (optional): label ALL clean headlines with Gemini zero-shot.

Run:  python src\\label_all_gemini.py

Same prompt and model as classifier B (src/classifier_b.py), 20 headlines per request.
About 235 requests and 45-60 minutes on the free tier. Answers are saved after every
request, so you can stop (Ctrl+C) and run it again later: it only asks for what is missing.
When every headline has a label, src/risk_index.py uses these labels instead of classifier A.

Output: data/processed/labels_b_all.csv (not uploaded)
"""
import os
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from classifier_b import BATCH_SIZE, WAIT_SECONDS, ask_gemini, parse_answer

ROOT = Path(__file__).resolve().parent.parent
CLEAN_FILE = ROOT / "data" / "processed" / "headlines_clean.csv"
OUT_FILE = ROOT / "data" / "processed" / "labels_b_all.csv"


def main() -> None:
    from google import genai
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    if not api_key:
        sys.exit("Missing GEMINI_API_KEY in .env")
    client = genai.Client(api_key=api_key)

    clean = pd.read_csv(CLEAN_FILE)
    done = pd.read_csv(OUT_FILE) if OUT_FILE.exists() else pd.DataFrame(columns=["url", "label_b"])
    done = done[done["label_b"] != "invalid"]
    todo = clean[~clean["url"].isin(done["url"])]   # keyed by URL: ids change when new data arrives
    n_req = -(-len(todo) // BATCH_SIZE)
    print(f"Model {model}. Done: {len(done)}, to do: {len(todo)} ({n_req} requests, "
          f"about {n_req * (WAIT_SECONDS + 3) / 60:.0f} minutes)")

    rows = done.to_dict("records")
    failed_in_a_row = 0
    for k, start in enumerate(range(0, len(todo), BATCH_SIZE), start=1):
        batch = todo.iloc[start:start + BATCH_SIZE]
        try:
            answer = parse_answer(ask_gemini(client, model, batch["title"].tolist()), len(batch))
            failed_in_a_row = 0
        except Exception as err:  # noqa: BLE001
            print(f"  request {k}: error ({str(err)[:70]}), skipped for now")
            answer = ["invalid"] * len(batch)
            failed_in_a_row += 1
            if failed_in_a_row >= 5:
                print("5 errors in a row (daily limit or outage?). Stopping; run again later.")
                break
            time.sleep(60)
        rows += [{"url": u, "label_b": a} for u, a in zip(batch["url"], answer)]
        pd.DataFrame(rows).to_csv(OUT_FILE, index=False)
        if k % 10 == 0 or k == n_req:
            ok = sum(r["label_b"] != "invalid" for r in rows)
            print(f"  {k}/{n_req} requests, {ok}/{len(clean)} headlines labelled")
        time.sleep(WAIT_SECONDS)

    result = pd.DataFrame(rows)
    labelled = set(result.loc[result["label_b"] != "invalid", "url"])
    missing = int((~clean["url"].isin(labelled)).sum())
    print(f"\nFinished this run. Still missing: {missing}. "
          + ("All done - now run: python src\\risk_index.py" if missing == 0 else "Run this script again later."))
    print(result.loc[result["label_b"] != "invalid", "label_b"].value_counts().to_string())


if __name__ == "__main__":
    main()
