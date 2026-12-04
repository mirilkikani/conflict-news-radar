"""Day 7: classifier B = Gemini zero-shot, compared with classifier A.

Run:  python src\\classifier_b.py

"Zero-shot" means Gemini gets only the 5 label definitions, no labelled examples
and no training. It labels the same 200 hand-labelled headlines, 20 per request,
and the script compares its scores with classifier A on exactly the same rows.

Needs a .env file with GEMINI_API_KEY (and optional GEMINI_MODEL).
Answers are saved after every request, so a rerun only asks for missing headlines.

Outputs (uploaded): results/predictions_b.csv, results/metrics_b.json
"""
import json
import os
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

ROOT = Path(__file__).resolve().parent.parent
LABEL_FILE = ROOT / "data" / "labels" / "labels.csv"
PRED_A_FILE = ROOT / "results" / "predictions_a_cv.csv"
PRED_B_FILE = ROOT / "results" / "predictions_b.csv"
METRICS_A_FILE = ROOT / "results" / "metrics_a.json"
METRICS_B_FILE = ROOT / "results" / "metrics_b.json"

LABELS = ["not_conflict", "protest", "armed_violence", "threat_coercion", "diplomacy"]
BATCH_SIZE = 20
WAIT_SECONDS = 10          # pause between requests (free tier)

SYSTEM_PROMPT = """You label news headlines about conflict. Give each headline exactly ONE label:
- not_conflict: sports, films, business, weather, health, ordinary crime (robbery, arson, stabbing,
  a killing with no political side), court cases about earlier events, accidents, or politics without conflict.
- protest: protests, demonstrations, strikes, boycotts, blockades, riots (also violent protests).
- armed_violence: attacks, airstrikes, missile or drone strikes, shelling, bombings, armed clashes,
  terror attacks, people killed or wounded in a political or armed conflict.
- threat_coercion: threats, warnings, troop moves, military exercises, sanctions, arrests of opponents,
  stopped terror plots, cyber attacks on governments or companies.
- diplomacy: talks, ceasefires, peace deals, agreements between conflict parties, mediation, aid.
If two labels fit, use this order: armed_violence > protest > threat_coercion > diplomacy > not_conflict.
Judge the meaning, not single words (a "verbal attack" or "attacking line-up" is not_conflict).
Answer ONLY with JSON: a list of objects like {"n": 1, "label": "protest"}, one per headline."""


def ask_gemini(client, model: str, headlines: list[str]) -> str:
    from google.genai import types
    numbered = "\n".join(f"{i}. {h}" for i, h in enumerate(headlines, start=1))
    response = client.models.generate_content(
        model=model,
        contents=f"Headlines:\n{numbered}",
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT, temperature=0,
                                           response_mime_type="application/json"),
    )
    return response.text or ""


def parse_answer(text: str, n_headlines: int) -> list[str]:
    """Return one label per headline; 'invalid' where Gemini gave nothing usable."""
    out = ["invalid"] * n_headlines
    try:
        items = json.loads(text)
    except json.JSONDecodeError:
        return out
    if isinstance(items, dict):            # sometimes wrapped: {"labels": [...]}
        items = next((v for v in items.values() if isinstance(v, list)), [])
    for item in items if isinstance(items, list) else []:
        try:
            n, label = int(item["n"]), str(item["label"]).strip().lower()
        except (KeyError, TypeError, ValueError):
            continue
        if 1 <= n <= n_headlines and label in LABELS:
            out[n - 1] = label
    return out


def label_with_gemini(labels: pd.DataFrame) -> pd.DataFrame:
    from google import genai
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    if not api_key:
        sys.exit("Missing GEMINI_API_KEY in .env (see .env.example)")
    client = genai.Client(api_key=api_key)

    done = pd.read_csv(PRED_B_FILE) if PRED_B_FILE.exists() else pd.DataFrame(columns=["id", "model_b"])
    done = done.loc[done["model_b"] != "invalid", ["id", "model_b"]]
    todo = labels[~labels["id"].isin(done["id"])]
    print(f"Model: {model}. Already labelled: {len(done)}, to do: {len(todo)}")

    rows = done.to_dict("records")
    for start in range(0, len(todo), BATCH_SIZE):
        batch = todo.iloc[start:start + BATCH_SIZE]
        for attempt in (1, 2, 3):
            try:
                t0 = time.time()
                answer = parse_answer(ask_gemini(client, model, batch["title"].tolist()), len(batch))
                print(f"  headlines {start + 1}-{start + len(batch)}: "
                      f"{sum(a != 'invalid' for a in answer)}/{len(batch)} labelled in {time.time() - t0:.1f} s")
                break
            except Exception as err:  # noqa: BLE001  (network, rate limit, server errors)
                wait = 30 * attempt
                print(f"  error ({str(err)[:70]}), retry in {wait} s")
                time.sleep(wait)
        else:
            answer = ["invalid"] * len(batch)
        rows += [{"id": i, "model_b": a} for i, a in zip(batch["id"], answer)]
        pd.DataFrame(rows).to_csv(PRED_B_FILE, index=False)
        time.sleep(WAIT_SECONDS)
    return pd.DataFrame(rows)


def main() -> None:
    labels = pd.read_csv(LABEL_FILE)
    preds_b = label_with_gemini(labels)

    df = labels[["id", "title", "label"]].merge(preds_b, on="id")
    if PRED_A_FILE.exists():
        df = df.merge(pd.read_csv(PRED_A_FILE)[["id", "model_a"]], on="id", how="left")
    invalid = int((df["model_b"] == "invalid").sum())
    df.rename(columns={"label": "my_label"}).to_csv(PRED_B_FILE, index=False)

    y, b = df["label"], df["model_b"]
    f1_b = f1_score(y, b, labels=LABELS, average="macro", zero_division=0)
    print(f"\n--- Gemini zero-shot on {len(df)} hand labels (invalid answers: {invalid}) ---")
    print(classification_report(y, b, labels=LABELS, zero_division=0, digits=2))
    print("Confusion matrix (rows = my label, columns = Gemini's label):")
    print(pd.DataFrame(confusion_matrix(y, b, labels=LABELS), index=LABELS, columns=LABELS).to_string())

    report_b = classification_report(y, b, labels=LABELS, zero_division=0, output_dict=True)
    result = {
        "test": "zero-shot on the 200 hand-labelled headlines (no training)",
        "model": os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite",
        "invalid_answers": invalid,
        "accuracy": round(accuracy_score(y, b), 3),
        "macro_f1": round(f1_b, 3),
        "per_label_f1": {k: round(report_b[k]["f1-score"], 3) for k in LABELS},
    }

    if "model_a" in df:
        a = df["model_a"]
        report_a = classification_report(y, a, labels=LABELS, zero_division=0, output_dict=True)
        agree = (a == b).mean()
        result["agreement_with_model_a"] = round(agree, 3)
        print("\n--- Comparison on the same 200 headlines ---")
        print(f"{'':<18}{'A: embeddings+LR':>18}{'B: Gemini':>12}")
        print(f"{'accuracy':<18}{accuracy_score(y, a):>18.3f}{accuracy_score(y, b):>12.3f}")
        print(f"{'macro F1':<18}{f1_score(y, a, labels=LABELS, average='macro', zero_division=0):>18.3f}{f1_b:>12.3f}")
        for k in LABELS:
            print(f"{'F1 ' + k:<18}{report_a[k]['f1-score']:>18.2f}{report_b[k]['f1-score']:>12.2f}")
        print(f"A and B give the same label on {agree:.0%} of headlines")
        print("Note: A is tested with 5-fold cross-validation, B needs no training.")

    METRICS_B_FILE.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"\nSaved {METRICS_B_FILE.relative_to(ROOT)} and {PRED_B_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
