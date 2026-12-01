# Data and licence notes

## Source: The GDELT Project
- What: news article metadata from the GDELT DOC 2.0 API
  (`https://api.gdeltproject.org/api/v2/doc/doc`), mode `artlist`.
- Fields we keep: title, URL, domain, language, source country, date seen.
- We do **not** download or store full article texts. Only headlines and links.
- Query: English-language articles that mention protest, riot, clashes, attack,
  airstrike, shelling, bombing, ceasefire, troops or sanctions.
- Limits: the API covers roughly the last 3 months, returns at most 250 articles
  per request, and answers "429 too many requests" when asked too fast. In our first
  runs most requests got a 429 even with 6-8 s pauses. The script therefore waits 20 s
  between requests, waits 30-240 s after a 429, saves each 12-hour window separately
  and only asks for missing windows on the next run. It reports how many windows are
  missing and how many hit the 250 limit (those windows are a sample, not every article).
- "Source country" is the publisher's country, not where the event happened.
  Event countries come later from named entity recognition (spaCy).

## Licence
GDELT's terms of use say its datasets are available for unlimited and unrestricted
academic, commercial or governmental use without fee, and may be redistributed,
as long as every use cites GDELT and links back to it.
Terms: https://www.gdeltproject.org/about.html#termsofuse

Headlines themselves are written by the news publishers. This project uses them only
for analysis, shows short headlines with a link to the original article, and keeps the
raw download out of the repository (`data/raw/` is in `.gitignore`).
Anyone can recreate it with `python src/fetch_gdelt.py`.

## Citation
Data: The GDELT Project, https://www.gdeltproject.org/ (DOC 2.0 API), accessed 2026.

## Planned comparison data (day 10)
Geopolitical Risk (GPR) Index by Dario Caldara and Matteo Iacoviello,
https://www.matteoiacoviello.com/gpr.htm
Cite: Caldara, D. and Iacoviello, M. (2022), "Measuring Geopolitical Risk,"
American Economic Review, 112(4), 1194-1225.
