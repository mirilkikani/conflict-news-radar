# Conflict News Radar

A Python NLP project that reads public news headlines about conflicts, sorts them by
event type, finds countries and actors, and builds a daily risk index per country.

**Status:** work in progress (day 1: setup). No results yet.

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

## Data
Headlines: [The GDELT Project](https://www.gdeltproject.org/). Licence notes follow with the data step.
