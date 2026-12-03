"""Day 4-5: label headlines by hand, one at a time, in the terminal.

Run:  python src\\label_tool.py              (label until you type q)
      python src\\label_tool.py --summary    (only show the counts)

The first run picks a fixed random sample of 200 clean headlines.
Your answers are saved after every headline in data/labels/labels.csv,
so you can stop any time and continue later.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN_FILE = ROOT / "data" / "processed" / "headlines_clean.csv"
LABEL_DIR = ROOT / "data" / "labels"
SAMPLE_FILE = LABEL_DIR / "sample_200.csv"
LABEL_FILE = LABEL_DIR / "labels.csv"
SAMPLE_SIZE = 200
SEED = 42

LABELS = {
    "0": "not_conflict",
    "1": "protest",
    "2": "armed_violence",
    "3": "threat_coercion",
    "4": "diplomacy",
}
HELP = "  ".join(f"{k}={v}" for k, v in LABELS.items()) + "   (add ? if unsure, b=back, q=quit)"


def load_sample() -> pd.DataFrame:
    if SAMPLE_FILE.exists():
        return pd.read_csv(SAMPLE_FILE)
    if not CLEAN_FILE.exists():
        sys.exit("No clean data found. Run: python src\\clean_headlines.py")
    clean = pd.read_csv(CLEAN_FILE)
    sample = clean.sample(SAMPLE_SIZE, random_state=SEED)[["id", "title", "url", "date"]]
    LABEL_DIR.mkdir(parents=True, exist_ok=True)
    sample.to_csv(SAMPLE_FILE, index=False, encoding="utf-8")
    print(f"Picked a fixed random sample of {SAMPLE_SIZE} headlines -> {SAMPLE_FILE.relative_to(ROOT)}")
    return sample


def load_labels() -> pd.DataFrame:
    if LABEL_FILE.exists():
        return pd.read_csv(LABEL_FILE)
    return pd.DataFrame(columns=["id", "title", "label", "unsure"])


def save_labels(labels: pd.DataFrame) -> None:
    labels.to_csv(LABEL_FILE, index=False, encoding="utf-8")


def summary(labels: pd.DataFrame) -> None:
    print(f"\nLabelled: {len(labels)} of {SAMPLE_SIZE}")
    if labels.empty:
        return
    counts = labels["label"].value_counts()
    for name in LABELS.values():
        n = int(counts.get(name, 0))
        print(f"  {name:<16} {n:>4}  ({n / len(labels):.0%})")
    print(f"  marked unsure    {int(labels['unsure'].astype(bool).sum()):>4}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()

    sample = load_sample()
    labels = load_labels()
    if args.summary:
        summary(labels)
        return

    print(HELP)
    while True:
        done = set(labels["id"])
        todo = sample[~sample["id"].isin(done)]
        if todo.empty:
            print("\nAll headlines are labelled.")
            break
        row = todo.iloc[0]
        print(f"\n[{len(done) + 1}/{SAMPLE_SIZE}]  {row['title']}")
        answer = input("label> ").strip().lower()

        if answer == "q":
            break
        if answer == "b":
            if labels.empty:
                print("Nothing to undo.")
            else:
                print(f"Removed last label: {labels.iloc[-1]['title'][:60]}...")
                labels = labels.iloc[:-1]
                save_labels(labels)
            continue
        unsure = answer.endswith("?")
        key = answer.rstrip("?")
        if key not in LABELS:
            print("Please type a number 0-4 (or b / q).  " + HELP)
            continue
        new = pd.DataFrame([{"id": row["id"], "title": row["title"],
                             "label": LABELS[key], "unsure": unsure}])
        labels = new if labels.empty else pd.concat([labels, new], ignore_index=True)
        save_labels(labels)

    summary(labels)


if __name__ == "__main__":
    main()
