# Conflict News Radar

[![tests](https://github.com/mirilkikani/conflict-news-radar/actions/workflows/tests.yml/badge.svg)](https://github.com/mirilkikani/conflict-news-radar/actions/workflows/tests.yml)

**Live dashboard:** https://conflict-news-radar.streamlit.app/

![Conflict News Radar dashboard: country ranking by severity points](docs/app_screenshot.png)

**Question:** can a small Python NLP pipeline turn public news headlines into a useful
daily risk signal per country, and how well does it hold up when checked by hand and
against an official index?

The radar reads public news headlines about conflict, sorts each one into an event type,
finds the countries and actors named, gives it a severity score from 0 to 10, and builds a
daily risk index per country, shown in a Streamlit dashboard.

> The numbers in this README are the first month (3-29 Nov 2026). The dashboard updates itself
> once a day with GitHub Actions (see "Daily update" below).

## Results in short
| What | Result |
|---|---|
| Headlines | 6,963 downloaded -> **4,685 clean** (24 days, 3-29 Nov 2026) |
| Test set | **200 headlines labelled by hand** with a written guide |
| Classifier A: embeddings + Logistic Regression | macro F1 **0.60** (5-fold cross-validation) |
| Classifier B: Gemini zero-shot (used for the index) | macro F1 **0.77**, accuracy 0.85 |
| Countries found (spaCy + country list) | in 81% of conflict headlines; hand check 47% -> **80%** fully correct |
| Top countries (severity points per 100 headlines) | United States 15.1, Russia 10.5, Iran 10.2, Ukraine 9.6, Israel 8.6 |
| Biggest single spike | Poland on 7 Nov: the Kraków mass shooting |
| Check against the GPR Index | **no match** (r = -0.39; -0.15 after removing a weekend effect) |
| Tests | 25 pytest tests, run by GitHub Actions on every push and pull request |

## How it works
```
GDELT news API -> clean + remove duplicates -> label event type (Gemini / classifier A)
   -> find countries + actors (spaCy + country list) -> severity 0-10
   -> daily index per country -> Streamlit dashboard
```

## 1. Data
- **Headlines:** [The GDELT Project](https://www.gdeltproject.org/) DOC 2.0 API: English headlines
  that mention protest, riot, clashes, attack, airstrike, shelling, bombing, ceasefire, troops or
  sanctions, asked in 12-hour windows (max 250 per request). Only titles and links are kept, never
  article texts. GDELT allows unlimited use and redistribution with citation.
  Details and limits: [docs/DATA.md](docs/DATA.md).
- **Comparison:** daily Geopolitical Risk (GPR) Index by Caldara and Iacoviello (2022, AER),
  [matteoiacoviello.com/gpr.htm](https://www.matteoiacoviello.com/gpr.htm), CC BY, downloaded 6 Dec 2026.
- Raw downloads stay out of the repository (`data/raw/` and `data/processed/` are in `.gitignore`).

## 2. Cleaning (`src/clean_headlines.py`)
| Step | Rows | Removed |
|---|---:|---:|
| Raw headlines (saved windows) | 6,963 | |
| Duplicate URLs | 6,932 | 31 |
| Fewer than 4 words after cleaning | 6,855 | 77 |
| Duplicate titles (same story on many sites) | **4,685** | 2,170 |

Also removed: website names ("... | Ludhiana News") and GDELT's extra spaces ("Ex - Brit ," -> "Ex-Brit,").
One story ("DWP confirms it was targeted by cyber attack") appeared 85 times before de-duplication.

## 3. Hand-labelled test set (`src/label_tool.py`)
200 randomly picked clean headlines, 5 labels, rules in [docs/LABELLING_GUIDE.md](docs/LABELLING_GUIDE.md).
I labelled every headline myself; Claude cross-checked the labels against the guide, and I corrected
the ones that broke a rule. Mix: 144 not_conflict, 22 armed_violence, 14 threat_coercion,
11 diplomacy, 9 protest. 72% of a random sample is not about conflict at all.

## 4. Two classifiers, same test
| On the 200 hand labels | Accuracy | Macro F1 |
|---|---:|---:|
| Always "not_conflict" (baseline) | 0.720 | 0.167 |
| TF-IDF words + Logistic Regression | 0.725 | 0.308 |
| **A:** `all-MiniLM-L6-v2` embeddings + Logistic Regression | 0.800 | 0.602 |
| **B:** Gemini `gemini-3.5-flash-lite` zero-shot (definitions only) | **0.850** | **0.769** |

| F1 per label | A | B |
|---|---:|---:|
| not_conflict | 0.91 | 0.90 |
| protest | 0.67 | 0.76 |
| armed_violence | 0.65 | 0.89 |
| threat_coercion | 0.24 | 0.69 |
| diplomacy | 0.54 | 0.61 |

- Gemini is much better on rare, fuzzy labels; A has only 9-22 examples per conflict label.
- Gemini over-calls conflict: 24 of 144 not_conflict headlines got a conflict label (diplomacy precision 0.45).
- A is free, offline, fast and deterministic; B needs a key and internet (3 of 10 requests got "503 busy").
- A is tested with 5-fold cross-validation; B needs no training. Gemini's prompt uses the same rules as my
  guide, and the labels were cross-checked by another AI, which may favour B.
- Gemini then labelled all 4,685 headlines (235 requests, 0 invalid answers); it agrees with A on 75%.

## 5. Countries and actors (`src/ner_countries.py`)
spaCy `en_core_web_sm` finds places, nationalities, organisations and people; a country list adds
country names, nationalities, capitals, big cities, US states and leaders (Trump -> United States).
| Headlines with at least one country | spaCy only | spaCy + list |
|---|---:|---:|
| All 4,685 | 38% | 52% |
| 1,690 conflict headlines | 68% | 81% |

Hand check of the same 30 random conflict headlines: 14/30 fully correct (47%) before the list was
extended, **24/30 (80%)** after (4 partly, 2 wrong).

## 6. Severity score and daily index (`src/risk_index.py`)
Severity 0-10 = label points (not_conflict 0, diplomacy 1, protest 2, threat_coercion 3,
armed_violence 5) + killed/dead +2, injured +1, 10+ dead +1, 100+ dead +1, heavy weapons +1.
**Daily country index** = that country's severity points per 100 headlines seen that day (so days with
more or fewer downloaded headlines stay comparable); a headline naming several countries shares its points.

- 1,946 headlines with severity > 0; global index median 145 per day (min 65, max 207 on 21 Nov).
- Top countries: United States 15.1, Russia 10.5, Iran 10.2, Ukraine 9.6, Israel 8.6, Poland 6.6,
  Palestine 6.1. The same top 7 come out with classifier A's labels.
- Highest single day: Poland on 7 Nov (52.8) - the Kraków mass shooting ("At least 6 killed,
  15 wounded in Poland shooting").

## 7. Check against the GPR Index (`src/compare_gpr.py`)
| Pair (22 days with 50+ headlines) | Pearson r | p | Weekend effect removed: r | p |
|---|---:|---:|---:|---:|
| Our global index vs GPRD | -0.39 | 0.072 | -0.15 | 0.514 |
| Our attacks index vs GPRD_ACT | -0.59 | 0.004 | -0.44 | 0.041 |
| Our threats index vs GPRD_THREAT | 0.21 | 0.351 | 0.10 | 0.661 |

**Our index does not follow the GPR Index.** GPR is about 30% lower at weekends (newspapers print less),
while our attacks index is about 50% higher (weekday 74, weekend 112). The bigger reason is the design:
GPR is the share of *all* newspaper articles about geopolitical risk; our index is the severity *inside*
a conflict-keyword search, so it measures how violent conflict news is, not how much of it there is.
Fix for a next version: divide by the volume of all news (GDELT timeline mode) and collect more months.

## What went wrong (and what I changed)
- **The news API kept blocking me.** Most requests got "429 too many requests"; the first 30-day download
  had 36 of 60 windows empty, which my first script counted as "no news". I added retries, long back-off
  and per-window saving so reruns only fill gaps. 21 windows are still missing; I moved on and flag thin days.
- **My first 100 labels were all 0.** I misunderstood the instruction and relabelled everything.
- **Keyword trap.** I first labelled by words ("attack", "deal") instead of meaning: a verbal attack or a
  Black Friday "deal" is not conflict. The guide check found many such labels; they were corrected.
- **spaCy read "Kyiv" as a person.** The small model misses places, so I added a country list.
- **My first country check was only 47% correct**, mostly cities and leaders not linked to a country;
  after extending the list, the same 30 headlines were 80% correct.
- **Gemini was busy.** "503 model unavailable" in several batches; batches are saved and retried.
- **A crime statistic got severity 9** ("South Africa crime stats: 581 women killed ...") because Gemini
  labelled it as conflict; label errors flow straight into the score.
- **The index did not match the official GPR Index**, which showed me that the denominator was wrong
  for measuring the amount of risk (see section 7).
- **Known rule gap:** "kills 500" (number after the verb) gets no extra points for the number of dead;
  a test documents it.

## Limitations
- One month of English headlines with gaps; the source country is the publisher's, not the event's.
- The severity score is a simple hand-made rule; attacker and target both get points.
- Only 200 hand labels; protest (9) and diplomacy (11) scores are uncertain.
- The index measures news coverage, not real event counts.
- The GPR comparison and model scores are from the first month and are not recomputed daily.

## Daily update (GitHub Actions)
`.github/workflows/daily_update.yml` runs once a day on GitHub's servers (scheduled for 06:15 German time;
GitHub often starts free scheduled jobs several hours late, so in practice it runs in the evening):
it downloads the last 3 days of headlines (only missing windows), cleans them, labels new headlines
with Gemini (falls back to classifier A if Gemini is busy), finds countries, scores them and commits
the new result files. Streamlit then shows the new data. The saved news windows and Gemini's labels are
kept in the repository so each run only does new work. The Gemini key is a GitHub secret, never in the code.
The news API may refuse some requests (429); missing windows are tried again the next day.

## Run it yourself
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env          # add your own GEMINI_API_KEY (only for Gemini steps)
python src\update_all.py        # or --no-gemini to use classifier A only
streamlit run app\streamlit_app.py
pytest -q                       # tests (light set: pip install -r requirements-dev.txt)
```

## Project structure
```
app/streamlit_app.py        dashboard start file with the page menu (reads results/ only)
app/common.py               shared data loading, colours and page style
app/views/                  pages: overview, country passport, headlines, how it works
src/fetch_gdelt.py          download headlines (resumable, handles 429)
src/clean_headlines.py      cleaning with counts
src/label_tool.py           hand labelling in the terminal
src/classifier_a.py         embeddings + Logistic Regression, baselines, cross-validation
src/classifier_b.py         Gemini zero-shot on the test set + comparison
src/label_all_gemini.py     Gemini labels for all headlines
src/ner_countries.py        spaCy NER + country list, hand check
src/risk_index.py           severity score, daily country and global index
src/compare_gpr.py          comparison with the GPR Index
src/export_app_data.py      small tables for the dashboard (headlines, country totals for the map)
src/update_all.py           runs every step in order
data/labels/                200 hand labels + the fixed sample
docs/                       data notes, labelling guide, cleaning counts
results/                    scores, indexes, checks (small CSV/JSON)
tests/                      25 pytest tests
.github/workflows/tests.yml GitHub Actions: tests
.github/workflows/daily_update.yml GitHub Actions: daily data update
```

## Tools
Python, pandas, requests, scikit-learn, sentence-transformers (MiniLM), Google Gemini API, spaCy,
pycountry, SciPy, Streamlit, Altair, pytest, GitHub Actions. Worked with feature branches and pull requests.

## Credits
Data: The GDELT Project (headlines and links); GPR Index by Dario Caldara and Matteo Iacoviello,
"Measuring Geopolitical Risk," American Economic Review 112(4), 2022 (CC BY).
Built by **Miril Kikani** - [GitHub](https://github.com/mirilkikani).
