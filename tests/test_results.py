"""The app depends on these result files: check they exist and make sense."""
import json
from pathlib import Path

import pandas as pd

RESULTS = Path(__file__).resolve().parent.parent / "results"
LABELS = {"not_conflict", "protest", "armed_violence", "threat_coercion", "diplomacy"}


def test_hand_labels_complete_and_valid():
    labels = pd.read_csv(Path(__file__).resolve().parent.parent / "data" / "labels" / "labels.csv")
    assert len(labels) == 200
    assert labels["id"].is_unique
    assert set(labels["label"]) <= LABELS


def test_metrics_are_between_zero_and_one():
    a = json.loads((RESULTS / "metrics_a.json").read_text(encoding="utf-8"))
    b = json.loads((RESULTS / "metrics_b.json").read_text(encoding="utf-8"))
    scores = [s["macro_f1"] for s in a["scores"].values()] + [b["macro_f1"], b["accuracy"]]
    assert all(0 <= s <= 1 for s in scores)


def test_app_tables_have_the_needed_columns():
    country = pd.read_csv(RESULTS / "daily_country_index.csv")
    heads = pd.read_csv(RESULTS / "app_headlines.csv")
    assert {"date", "country", "index", "index_7d", "headlines"} <= set(country.columns)
    assert {"date", "title", "url", "label", "severity", "countries"} <= set(heads.columns)
    assert heads["severity"].between(1, 10).all()
    assert (country["index"] >= 0).all()


def test_country_totals_have_map_codes():
    totals = pd.read_csv(RESULTS / "country_totals.csv")
    assert {"country", "points", "headlines", "iso_num"} <= set(totals.columns)
    assert totals["points"].is_monotonic_decreasing
    assert totals["iso_num"].notna().mean() > 0.9
