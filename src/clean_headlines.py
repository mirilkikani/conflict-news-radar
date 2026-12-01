"""Day 3: clean the downloaded headlines and count every step.

Run:  python src\\clean_headlines.py

Input:  every saved window in data/raw/windows/*.json
Output: data/processed/headlines_clean.csv   (not uploaded, see .gitignore)
        docs/cleaning_counts.csv             (the counts, uploaded for the README)
"""
import html
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
WINDOW_DIR = ROOT / "data" / "raw" / "windows"
OUT_FILE = ROOT / "data" / "processed" / "headlines_clean.csv"
COUNTS_FILE = ROOT / "docs" / "cleaning_counts.csv"
MIN_WORDS = 4


def domain_words(domain: str) -> str:
    """'timesofindia.indiatimes.com' -> 'timesofindiaindiatimescom' (for name matching)."""
    return re.sub(r"[^a-z0-9]", "", str(domain).lower())


def is_site_name(part: str, domain: str) -> bool:
    """True if a short title part looks like the website's name."""
    words = re.findall(r"[a-z0-9]+", part.lower())
    if not words or len(words) > 5:
        return False
    dom = domain_words(domain)
    return any(len(w) >= 4 and w in dom for w in words)


def fix_spacing(text: str) -> str:
    """GDELT puts spaces around punctuation: 'Ex - Brit , says Dr . X' -> 'Ex-Brit, says Dr. X'."""
    text = re.sub(r"(\d) , (\d{3})\b", r"\1,\2", text)          # 2 , 500 -> 2,500
    text = re.sub(r"(\w) - (\w)", r"\1-\2", text)            # Ex - Brit -> Ex-Brit
    text = re.sub(r"\s+([,.:;?!%)])", r"\1", text)           # word , -> word,
    text = re.sub(r"([($])\s+", r"\1", text)                 # ( word -> (word
    return text


def clean_title(title, domain) -> str:
    if not isinstance(title, str):
        return ""
    text = html.unescape(title)
    text = re.sub(r"\s+", " ", text).strip()

    # Remove the website name at the end: "... | Ludhiana News", "... – Tribune"
    for sep in (" | ", " – ", " — ", " - "):
        parts = text.split(sep)
        if len(parts) > 1 and (sep == " | " and len(parts[-1].split()) <= 5
                               or is_site_name(parts[-1], domain)):
            text = sep.join(parts[:-1]).strip()
        # Remove the website name at the start: "Bangkok Post - New releases ..."
        parts = text.split(sep)
        if len(parts) > 1 and is_site_name(parts[0], domain):
            text = sep.join(parts[1:]).strip()

    text = fix_spacing(text)
    return re.sub(r"\s+", " ", text).strip(" -|–—")


def normalise(title: str) -> str:
    """Key for finding duplicates: lowercase letters and digits only."""
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def load_windows() -> pd.DataFrame:
    rows = []
    for f in sorted(WINDOW_DIR.glob("*.json")):
        for a in json.loads(f.read_text(encoding="utf-8")):
            rows.append({
                "title_raw": a.get("title"),
                "url": a.get("url"),
                "domain": a.get("domain"),
                "language": a.get("language"),
                "source_country": a.get("sourcecountry"),
                "seen_date": a.get("seendate"),
            })
    return pd.DataFrame(rows)


def main() -> None:
    counts = []

    def step(name: str, frame: pd.DataFrame) -> None:
        removed = counts[-1][1] - len(frame) if counts else 0
        counts.append((name, len(frame), removed))
        print(f"{name:<38} {len(frame):>6} rows   (removed {removed})")

    df = load_windows()
    if df.empty:
        print("No saved windows found. Run python src\\fetch_gdelt.py first.")
        return
    step("1. Raw headlines (all saved windows)", df)

    df = df[df["title_raw"].fillna("").str.strip() != ""]
    step("2. Without empty titles", df)

    df = df[df["language"] == "English"]
    step("3. English only", df)

    df["seen_date"] = pd.to_datetime(df["seen_date"], format="%Y%m%dT%H%M%SZ", utc=True, errors="coerce")
    df = df.dropna(subset=["seen_date"]).sort_values("seen_date")
    step("4. With a valid date", df)

    df = df.drop_duplicates(subset="url", keep="first")
    step("5. Without duplicate URLs", df)

    df["title"] = [clean_title(t, d) for t, d in zip(df["title_raw"], df["domain"])]
    df = df[df["title"].str.split().str.len() >= MIN_WORDS]
    step(f"6. At least {MIN_WORDS} words after cleaning", df)

    df["title_key"] = df["title"].map(normalise)
    df = df.drop_duplicates(subset="title_key", keep="first")
    step("7. Without duplicate titles", df)

    df["date"] = df["seen_date"].dt.strftime("%Y-%m-%d")
    df = df.reset_index(drop=True)
    df.insert(0, "id", range(1, len(df) + 1))
    out = df[["id", "title", "title_raw", "url", "domain", "source_country", "seen_date", "date"]]

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_FILE, index=False, encoding="utf-8")
    COUNTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(counts, columns=["step", "rows", "removed"]).to_csv(COUNTS_FILE, index=False)

    per_day = out["date"].value_counts().sort_index()
    print(f"\nSaved {len(out)} clean headlines to {OUT_FILE.relative_to(ROOT)}")
    print(f"Days with headlines: {len(per_day)} ({per_day.index.min()} to {per_day.index.max()})")
    print(f"Headlines per day: min {per_day.min()}, median {int(per_day.median())}, max {per_day.max()}")
    print("\n5 random examples (before -> after):")
    for _, r in out.sample(5, random_state=42).iterrows():
        print(f"  {r['title_raw']!r}\n  -> {r['title']!r}")


if __name__ == "__main__":
    main()
