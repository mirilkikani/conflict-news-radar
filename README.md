# Conflict News Radar

A Python NLP project that reads public news headlines about conflicts, sorts them by
event type, finds countries and actors, and builds a daily risk index per country.

**Status:** work in progress (day 6: classifier A).

## Planned steps
1. Collect headlines from the GDELT Project
2. Clean them and record the counts
3. Hand-label a test set
4. Compare two classifiers
5. Find countries and actors (spaCy)
6. Severity score and daily risk index
7. Compare with the Geopolitical Risk (GPR) Index
8. Streamlit dashboard, tests, GitHub Actions

## Setup (Windows, PowerShell)
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\check_setup.py
```

## Cleaning (day 3)
`python src\clean_headlines.py` removes empty titles, duplicate URLs, website names
(for example "... | Ludhiana News"), GDELT's extra spaces ("Ex - Brit ," -> "Ex-Brit,"),
very short titles and duplicate titles. Every step is counted in
[docs/cleaning_counts.csv](docs/cleaning_counts.csv).

| Step | Rows | Removed |
|---|---:|---:|
| Raw headlines (saved windows) | 6,963 | |
| Duplicate URLs | 6,932 | 31 |
| Fewer than 4 words after cleaning | 6,855 | 77 |
| Duplicate titles (same story on many sites) | 4,685 | 2,170 |

4,685 clean headlines over 24 days (3-29 Nov 2026); some 12-hour windows are still
missing because the API often answered "429 too many requests".

## Hand-labelled test set (days 4-5)
200 randomly picked clean headlines, labelled by me with 5 labels (not_conflict, protest,
armed_violence, threat_coercion, diplomacy) using the rules in
[docs/LABELLING_GUIDE.md](docs/LABELLING_GUIDE.md). Tool: `python src\label_tool.py`.
I labelled every headline myself; Claude cross-checked the labels against the guide,
and I corrected the ones that broke a rule. Final mix of 200:
144 not_conflict, 22 armed_violence, 14 threat_coercion, 11 diplomacy, 9 protest.

## Classifier A: embeddings + Logistic Regression (day 6)
Each headline becomes 384 numbers with `all-MiniLM-L6-v2` (small sentence-embedding model,
runs on CPU); a Logistic Regression with balanced class weights learns the 5 labels.
Tested with 5-fold stratified cross-validation on the 200 hand labels
(every headline is predicted by a model that never saw it). `python src\classifier_a.py`

| Model | Accuracy | Macro F1 |
|---|---:|---:|
| Always "not_conflict" (baseline) | 0.720 | 0.167 |
| TF-IDF words + Logistic Regression | 0.725 | 0.308 |
| **Embeddings + Logistic Regression** | **0.800** | **0.602** |

Per-label F1 (embeddings): not_conflict 0.91, protest 0.67, armed_violence 0.65,
diplomacy 0.54, threat_coercion 0.24. threat_coercion is the weakest: it is often
confused with armed_violence and diplomacy. Protest and diplomacy have only 9 and 11
examples, so their scores are uncertain.

## Data
Headlines: [The GDELT Project](https://www.gdeltproject.org/) (free, citation required).
See [docs/DATA.md](docs/DATA.md) for the query, limits and licence.

Download the headlines (about 8 minutes):
```
python src\fetch_gdelt.py
```
