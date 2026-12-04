"""Day 6: classifier A = sentence embeddings + Logistic Regression.

Run:  python src\\classifier_a.py

1. Tests the model on my 200 hand labels with 5-fold cross-validation:
   every headline is predicted by a model that never saw it.
   Two simple baselines are tested the same way, for comparison.
2. Trains the final model on all 200 labels and labels all clean headlines.

Outputs:
  results/metrics_a.json             scores (uploaded)
  results/predictions_a_cv.csv       cross-validation predictions (uploaded)
  data/processed/headlines_pred_a.csv  labels for all clean headlines (not uploaded)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parent.parent
LABEL_FILE = ROOT / "data" / "labels" / "labels.csv"
CLEAN_FILE = ROOT / "data" / "processed" / "headlines_clean.csv"
PRED_FILE = ROOT / "data" / "processed" / "headlines_pred_a.csv"
RESULTS_DIR = ROOT / "results"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"   # small: about 90 MB, runs on CPU
LABELS = ["not_conflict", "protest", "armed_violence", "threat_coercion", "diplomacy"]
SEED = 42


def embed(texts: list[str]) -> np.ndarray:
    """Turn each headline into 384 numbers that describe its meaning."""
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    return model.encode(texts, batch_size=64, show_progress_bar=len(texts) > 500,
                        normalize_embeddings=True)


def scores(y_true, y_pred) -> dict:
    return {
        "accuracy": round(accuracy_score(y_true, y_pred), 3),
        "macro_f1": round(f1_score(y_true, y_pred, labels=LABELS, average="macro", zero_division=0), 3),
    }


def main() -> None:
    labels = pd.read_csv(LABEL_FILE)
    if len(labels) < 200:
        print(f"Only {len(labels)} labels found; label all 200 first.")
    texts = labels["title"].tolist()
    y = labels["label"].to_numpy()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    print(f"Embedding {len(texts)} labelled headlines with {MODEL_NAME} ...")
    X = embed(texts)

    models = {
        "baseline_majority": (DummyClassifier(strategy="most_frequent"), X),
        "baseline_tfidf_logreg": (make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), min_df=1),
            LogisticRegression(max_iter=2000, class_weight="balanced")), np.array(texts)),
        "embeddings_logreg": (LogisticRegression(max_iter=2000, class_weight="balanced"), X),
    }

    results, preds = {}, {}
    for name, (model, features) in models.items():
        preds[name] = cross_val_predict(model, features, y, cv=cv)
        results[name] = scores(y, preds[name])

    print("\n--- 5-fold cross-validation on 200 hand labels ---")
    print(f"{'model':<24}{'accuracy':>10}{'macro F1':>10}")
    for name, s in results.items():
        print(f"{name:<24}{s['accuracy']:>10.3f}{s['macro_f1']:>10.3f}")

    best = preds["embeddings_logreg"]
    print("\nPer label (embeddings + Logistic Regression):")
    print(classification_report(y, best, labels=LABELS, zero_division=0, digits=2))
    cm = pd.DataFrame(confusion_matrix(y, best, labels=LABELS), index=LABELS, columns=LABELS)
    print("Confusion matrix (rows = my label, columns = model's label):")
    print(cm.to_string())

    RESULTS_DIR.mkdir(exist_ok=True)
    report = classification_report(y, best, labels=LABELS, zero_division=0, output_dict=True)
    out = {
        "test": "5-fold stratified cross-validation, 200 hand-labelled headlines",
        "embedding_model": MODEL_NAME,
        "scores": results,
        "per_label_f1_embeddings_logreg": {k: round(report[k]["f1-score"], 3) for k in LABELS},
        "label_counts": labels["label"].value_counts().to_dict(),
    }
    (RESULTS_DIR / "metrics_a.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    pd.DataFrame({"id": labels["id"], "title": texts, "my_label": y,
                  "model_a": best}).to_csv(RESULTS_DIR / "predictions_a_cv.csv", index=False)

    # Final model: train on all 200 labels, then label every clean headline.
    final = LogisticRegression(max_iter=2000, class_weight="balanced").fit(X, y)
    clean = pd.read_csv(CLEAN_FILE)
    print(f"\nLabelling all {len(clean)} clean headlines (takes 1-3 minutes) ...")
    Xa = embed(clean["title"].tolist())
    clean["label_a"] = final.predict(Xa)
    clean["confidence_a"] = final.predict_proba(Xa).max(axis=1).round(3)
    clean.to_csv(PRED_FILE, index=False, encoding="utf-8")
    print("Predicted labels for all clean headlines:")
    print(clean["label_a"].value_counts().to_string())
    print(f"\nSaved scores to results/metrics_a.json and labels to {PRED_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
