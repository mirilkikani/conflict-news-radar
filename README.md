# Conflict News Radar

[![tests](https://github.com/mirilkikani/conflict-news-radar/actions/workflows/tests.yml/badge.svg)](https://github.com/mirilkikani/conflict-news-radar/actions/workflows/tests.yml)

**Live dashboard:** https://conflict-news-radar.streamlit.app/

A Python NLP project that reads public news headlines about conflicts, sorts them by
event type, finds countries and actors, and builds a daily risk index per country.

**Status:** work in progress (day 12: tests and GitHub Actions). The dashboard is a snapshot of 3-29 Nov 2026.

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

## Classifier B: Gemini zero-shot, and the comparison (day 7)
Gemini (`gemini-3.5-flash-lite`, temperature 0) gets only the 5 label definitions, no examples
and no training, and labels the same 200 headlines (20 per request, 0 invalid answers).
`python src\classifier_b.py`

| On the same 200 hand labels | A: embeddings + LR | B: Gemini zero-shot |
|---|---:|---:|
| Accuracy | 0.800 | **0.850** |
| Macro F1 | 0.602 | **0.769** |
| F1 not_conflict | **0.91** | 0.90 |
| F1 protest | 0.67 | **0.76** |
| F1 armed_violence | 0.65 | **0.89** |
| F1 threat_coercion | 0.24 | **0.69** |
| F1 diplomacy | 0.54 | **0.61** |

A and B give the same label on 73% of headlines.

What this shows:
- Gemini is clearly better on the rare and fuzzy labels (threat_coercion 0.69 vs 0.24),
  because it understands the definitions; A has only 9-22 examples per conflict label.
- Gemini over-calls conflict: 24 of 144 not_conflict headlines got a conflict label
  (11 of them diplomacy, so diplomacy precision is only 0.45).
- Trade-offs: A is free, runs offline in seconds and gives the same answer every time.
  B needs an API key and internet, and the free tier answered "503 model unavailable"
  3 times in 10 requests (the script retried).

Fairness notes: A is tested with 5-fold cross-validation, B needs no training. Gemini's
prompt contains the same rules as my labelling guide, and some hard-case rules were written
while labelling, which may favour B. The labels were cross-checked with another AI (Claude),
which could make them closer to how language models judge.

## Countries and actors (day 8)
spaCy's small English model (`en_core_web_sm`) finds places, nationalities, organisations and
people. It misses some places (it read "Kyiv" as a person), so a country word list
(country names, nationalities like "Russian", capitals and big cities) is added.
`python src\ner_countries.py`

| Headlines with at least one country | spaCy only | spaCy + country list |
|---|---:|---:|
| All 4,685 headlines | 38% | 52% |
| 1,690 conflict headlines (model A) | 68% | 81% |

Hand check of 30 random conflict headlines (same 30 before and after):
first version 14/30 fully correct (47%); after adding nationalities, cities, US states and
leaders (Trump -> United States, Putin -> Russia) 24/30 fully correct (80%), 4 partly, 2 wrong.
My first check was also stricter than the rule; the rule is now printed in the tool.

Top countries in conflict headlines: United States 415, Iran 282, Russia 250, Ukraine 230,
Israel 183, Palestine 113, Saudi Arabia 81, Yemen 74. Top other actors: UN 33, NATO 16, EU 15.
The United States is high partly because "Trump" is counted as the United States.
Limits: a country is counted when it is named, also when it is the attacker and not the
place of the event; some "actors" are noise (places like "Hormuz", section names).

## Severity score and daily risk index (day 9)
Each headline gets a severity score from 0 to 10: base points for its label (not_conflict 0,
diplomacy 1, protest 2, threat_coercion 3, armed_violence 5) plus points for harm words
(killed/dead +2, injured +1, 10+ dead +1, 100+ dead +1, heavy weapons +1 for attacks).
The **daily country index** = that country's severity points per 100 headlines seen that day,
so days with more or fewer downloaded headlines stay comparable. A headline that names
several countries shares its points between them. `python src\risk_index.py`

Final version with **Gemini labels for all 4,685 headlines** (`python src\label_all_gemini.py`,
235 requests, 0 invalid answers after re-running the batches that got "503 busy"):
- Gemini labels: 2,739 not_conflict, 690 armed_violence, 617 threat_coercion, 365 diplomacy,
  274 protest. It agrees with classifier A on 75% of headlines.
- 1,946 headlines with severity > 0; global index per day: median 145 points per 100 headlines
  (min 65, max 207 on 21 Nov). 4 Nov and 15 Nov have fewer than 50 headlines (flagged).
- Highest countries over the period: United States 15.1, Russia 10.5, Iran 10.2, Ukraine 9.6,
  Israel 8.6, Poland 6.6, Palestine 6.1 (points per 100 headlines).
- Highest single day: Poland on 7 Nov (52.8, the Kraków mass shooting: "At least 6 killed,
  15 wounded in Poland shooting"), then the United States on 13, 10 and 18 Nov.
- (With classifier A labels the top 7 countries are the same; order: US, Iran, Israel, Russia,
  Ukraine, Poland, Palestine.)

Limits: the score is a simple, hand-made rule, not a trained model; the index measures how
much and how severe the news coverage is, not the real number of events; attacker and target
countries both get points; label errors pass into the score (for example "South Africa
crime stats: 581 women killed..." got severity 9 although it is crime statistics).

## Check against the Geopolitical Risk (GPR) Index (day 10)
The daily GPR Index (Caldara and Iacoviello) counts articles about geopolitical tension in
10 US, UK and Canadian newspapers. I compared it day by day with our index on the 22 days
that have at least 50 headlines. `python src\compare_gpr.py`

| Pair (22 days) | Pearson r | p | Weekend effect removed: r | p |
|---|---:|---:|---:|---:|
| Our global index vs GPRD | -0.39 | 0.072 | -0.15 | 0.514 |
| Our attacks index vs GPRD_ACT (events) | -0.59 | 0.004 | -0.44 | 0.041 |
| Our threats index vs GPRD_THREAT | 0.21 | 0.351 | 0.10 | 0.661 |

**Result: our daily index does not follow the GPR Index; for attacks it even moves the
other way.** Part of this is a weekend effect: GPR is about 30% lower at weekends
(newspapers print less), while our attacks index is about 50% higher (weekday 74, weekend
112). After removing that, the global and threat pairs show no relation and the attacks
pair stays weakly negative. The top days also differ (ours: 21, 22 and 7 Nov; GPR: 18, 19
and 27 Nov).

Why, as far as I can tell:
- Different sources: 10 printed newspapers vs. a sample of global online news from GDELT
  (at most 250 per 12 hours, with missing windows).
- Different meaning: GPR is the share of *all* articles that talk about geopolitical risk.
  Our index is the severity of headlines *within* a conflict-keyword search, so it measures
  how violent the conflict news is, not how much conflict news there is.
- Only 22 days, so all of these numbers are uncertain.

A possible fix: divide by the volume of all news (GDELT's timeline mode) instead of by the
conflict-keyword headlines, and collect a longer period.

GPR data: Caldara, D. and Iacoviello, M. (2022), "Measuring Geopolitical Risk," American
Economic Review 112(4); downloaded from https://www.matteoiacoviello.com/gpr.htm on
6 Dec 2026 (CC BY).

## Tests (day 12)
25 tests with `pytest` check the cleaning rules, the severity score, the country finder,
the parsing of Gemini's answers and the result files the app needs. GitHub Actions runs
them on every push and pull request (badge at the top). One test documents a known limit:
"kills 500" (number after the verb) gets no extra points for the number of dead.
```
pip install -r requirements-dev.txt
pytest -q
```

## Data
Headlines: [The GDELT Project](https://www.gdeltproject.org/) (free, citation required).
See [docs/DATA.md](docs/DATA.md) for the query, limits and licence.

Download the headlines (about 8 minutes):
```
python src\fetch_gdelt.py
```
