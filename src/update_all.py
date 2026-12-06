"""Day 13: refresh the whole radar with one command.

Run:  python src\\update_all.py              (all steps, Gemini labels)
      python src\\update_all.py --no-gemini  (skip Gemini, use classifier A)

Steps (each one is a script you can also run alone):
  1. fetch_gdelt.py        download headlines of the last 30 days (only missing windows)
  2. clean_headlines.py    clean and remove duplicates
  3. classifier_a.py       embeddings + Logistic Regression labels for all headlines
  4. ner_countries.py      countries and actors
  5. label_all_gemini.py   Gemini labels for new headlines (skipped with --no-gemini)
  6. risk_index.py         severity score and daily index
  7. export_app_data.py    small table for the dashboard
  8. compare_gpr.py        GPR comparison (only if a GPR file is in data/raw/gpr/)
Afterwards: commit and push; the live dashboard updates itself from GitHub.
Expect 20-60 minutes, mostly waiting for the news API and Gemini.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"


def run(script: str, *args: str, must_work: bool = True) -> bool:
    print(f"\n=== {script} {' '.join(args)} ===", flush=True)
    t0 = time.time()
    result = subprocess.run([sys.executable, str(SRC / script), *args], cwd=ROOT)
    ok = result.returncode == 0
    print(f"--- {script}: {'OK' if ok else 'FAILED'} ({time.time() - t0:.0f} s)")
    if not ok and must_work:
        sys.exit(f"Stopped: {script} failed. Fix the error above, then run update_all.py again.")
    return ok


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-gemini", action="store_true", help="use classifier A labels only")
    parser.add_argument("--days", default="30", help="days to download (default 30)")
    args = parser.parse_args()

    run("fetch_gdelt.py", "--days", args.days)
    run("clean_headlines.py")
    run("classifier_a.py")
    run("ner_countries.py")
    if not args.no_gemini:
        run("label_all_gemini.py", must_work=False)   # if Gemini is busy, the index falls back to A
    run("risk_index.py")
    run("export_app_data.py")
    if any((ROOT / "data" / "raw" / "gpr").glob("*.xls*")):
        run("compare_gpr.py", must_work=False)
    print("\nAll done. Now: git add . / git commit -m \"Update data\" / git push")


if __name__ == "__main__":
    main()
