"""Day 8: find countries and actors in every headline.

Run:  python src\\ner_countries.py            (all clean headlines)
      python src\\ner_countries.py --check    (I check 30 random results by hand)

Two methods, compared:
1. spaCy NER only: the small English model (en_core_web_sm) marks places (GPE),
   nationalities/groups (NORP), organisations (ORG) and people (PERSON).
2. spaCy + country list: also looks for country names, nationalities ("Russian")
   and big cities ("Kyiv", "Tehran") from a word list, because the small model
   misses some (for example it read "Kyiv" as a person).

Outputs:
  data/processed/headlines_ner.csv   countries + actors for every headline (not uploaded)
  results/ner_summary.json           coverage and top countries (uploaded)
  results/ner_check.csv              my hand check (uploaded, after --check)
"""
import argparse
import json
import re
from pathlib import Path

import pandas as pd
import pycountry
import spacy

ROOT = Path(__file__).resolve().parent.parent
CLEAN_FILE = ROOT / "data" / "processed" / "headlines_clean.csv"
PRED_A_FILE = ROOT / "data" / "processed" / "headlines_pred_a.csv"
OUT_FILE = ROOT / "data" / "processed" / "headlines_ner.csv"
SUMMARY_FILE = ROOT / "results" / "ner_summary.json"
CHECK_FILE = ROOT / "results" / "ner_check.csv"

# Short names for countries whose official name is long.
DISPLAY = {
    "Russian Federation": "Russia", "Iran, Islamic Republic of": "Iran",
    "Syrian Arab Republic": "Syria", "Korea, Republic of": "South Korea",
    "Korea, Democratic People's Republic of": "North Korea", "Viet Nam": "Vietnam",
    "Taiwan, Province of China": "Taiwan", "Palestine, State of": "Palestine",
    "Venezuela, Bolivarian Republic of": "Venezuela", "Bolivia, Plurinational State of": "Bolivia",
    "Moldova, Republic of": "Moldova", "Tanzania, United Republic of": "Tanzania",
    "Congo, The Democratic Republic of the": "DR Congo", "Lao People's Democratic Republic": "Laos",
    "Türkiye": "Turkey", "United States": "United States", "United Kingdom": "United Kingdom",
    "Czechia": "Czech Republic",
}

# Nationalities, short forms, capitals and places often used instead of the country name.
ALIASES = {
    "United States": ["US", "U.S.", "U. S.", "USA", "America", "American", "Americans", "Washington", "Pentagon", "White House"],
    "United Kingdom": ["UK", "U.K.", "Britain", "British", "Briton", "Britons", "England", "English", "Scotland", "Scottish", "Wales", "Welsh", "London"],
    "Russia": ["Russian", "Russians", "Moscow", "Kremlin"],
    "Ukraine": ["Ukrainian", "Ukrainians", "Kyiv", "Kiev", "Kharkiv", "Odesa", "Odessa", "Zaporizhzhia", "Donbas", "Crimea"],
    "Israel": ["Israeli", "Israelis", "Tel Aviv", "Jerusalem", "IDF"],
    "Palestine": ["Palestinian", "Palestinians", "Gaza", "West Bank", "Hamas"],
    "Iran": ["Iranian", "Iranians", "Tehran"],
    "China": ["Chinese", "Beijing", "Shenzhen", "Shanghai"],
    "Taiwan": ["Taiwanese", "Taipei"],
    "India": ["Indian", "Indians", "New Delhi", "Delhi", "Mumbai", "Kashmir"],
    "Pakistan": ["Pakistani", "Pakistanis", "Islamabad", "Karachi", "Balochistan", "Baloch", "Khyber Pakhtunkhwa"],
    "Afghanistan": ["Afghan", "Afghans", "Kabul", "Taliban"],
    "Syria": ["Syrian", "Syrians", "Damascus"],
    "Lebanon": ["Lebanese", "Beirut", "Hezbollah"],
    "Yemen": ["Yemeni", "Houthi", "Houthis", "Sanaa"],
    "Saudi Arabia": ["Saudi", "Saudis", "Riyadh"],
    "Iraq": ["Iraqi", "Iraqis", "Baghdad"],
    "Turkey": ["Turkish", "Ankara", "Istanbul"],
    "Germany": ["German", "Germans", "Berlin", "Cologne"],
    "France": ["French", "Paris"],
    "Poland": ["Polish", "Poles", "Warsaw"],
    "Sudan": ["Sudanese", "Khartoum", "Darfur"],
    "Somalia": ["Somali", "Mogadishu", "al-Shabaab"],
    "Nigeria": ["Nigerian", "Nigerians", "Abuja", "Lagos"],
    "Mali": ["Malian", "Bamako", "JNIM"],
    "Ethiopia": ["Ethiopian", "Addis Ababa", "Tigray"],
    "Colombia": ["Colombian", "Bogota"],
    "Mexico": ["Mexican", "Mexicans"],
    "Venezuela": ["Venezuelan", "Caracas"],
    "North Korea": ["North Korean", "Pyongyang"],
    "South Korea": ["South Korean", "Seoul"],
    "Japan": ["Japanese", "Tokyo"],
    "Bangladesh": ["Bangladeshi", "Dhaka"],
    "Myanmar": ["Burma", "Burmese", "Rohingya"],
    "Libya": ["Libyan", "Tripoli", "Benghazi"],
    "Egypt": ["Egyptian", "Cairo"],
    "Qatar": ["Qatari", "Doha"],
    "Canada": ["Canadian", "Canadians", "Ottawa"],
    "Australia": ["Australian", "Australians", "Sydney", "Melbourne", "Canberra"],
    "Kuwait": ["Kuwaiti"],
    "Finland": ["Finnish"],
    "Latvia": ["Latvian"],
    "Denmark": ["Danish", "Copenhagen"],
    "Haiti": ["Haitian"],
    "Cuba": ["Cuban", "Havana"],
    "Netherlands": ["Dutch", "Amsterdam", "The Hague"],
    "Belgium": ["Belgian", "Brussels"],
    "Italy": ["Italian", "Italians", "Rome"],
    "Spain": ["Spanish", "Madrid"],
    "Ireland": ["Irish", "Dublin"],
    "Greece": ["Greek", "Athens"],
    "Sweden": ["Swedish", "Stockholm"],
    "Norway": ["Norwegian", "Oslo"],
    "Switzerland": ["Swiss", "Bern", "Geneva"],
    "Argentina": ["Argentine", "Argentinian", "Buenos Aires"],
    "Brazil": ["Brazilian", "Brasilia", "Sao Paulo"],
    "United Arab Emirates": ["UAE", "Emirati", "Abu Dhabi", "Dubai"],
    "Jordan": ["Jordanian", "Amman"],
    "Kenya": ["Kenyan", "Nairobi"],
    "South Africa": ["South African", "Johannesburg", "Cape Town", "Gauteng"],
    "Philippines": ["Filipino", "Manila"],
    "Indonesia": ["Indonesian", "Jakarta"],
    "Thailand": ["Thai", "Bangkok"],
    "Cambodia": ["Cambodian", "Phnom Penh"],
    "Serbia": ["Serbian", "Belgrade"],
    "Belarus": ["Belarusian", "Minsk"],
    "Georgia": ["Tbilisi"],
}

# Leaders often stand for their country in headlines ("Trump, Xi and Putin plan meeting").
LEADERS = {
    "United States": ["Trump", "Vance", "Rubio", "Hegseth"],
    "Russia": ["Putin", "Lavrov"],
    "China": ["Xi", "Xi Jinping"],
    "Ukraine": ["Zelensky", "Zelenskyy"],
    "Israel": ["Netanyahu"],
    "India": ["Modi"],
    "Turkey": ["Erdogan"],
    "Iran": ["Khamenei", "Pezeshkian"],
}
for _country, _names in LEADERS.items():
    ALIASES.setdefault(_country, []).extend(_names)

# Big cities and regions of countries that are often named alone.
US_PLACES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut",
             "Delaware", "Florida", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas",
             "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
             "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey",
             "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon",
             "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas",
             "Utah", "Vermont", "Virginia", "Wisconsin", "Wyoming", "Chicago", "Los Angeles",
             "Baltimore", "Minneapolis", "St. Paul", "Philadelphia", "Boston", "Seattle", "Atlanta",
             "Miami", "Houston", "Dallas", "Detroit", "San Francisco"]
UK_PLACES = ["Manchester", "Birmingham", "Liverpool", "Leeds", "Bradford", "Glasgow", "Edinburgh",
             "Belfast", "Dover", "Bristol"]
ALIASES["United States"].extend(US_PLACES)
ALIASES["United Kingdom"].extend(UK_PLACES)
ALIASES["Poland"].extend(["Krakow", "Kraków", "Gdansk"])
ALIASES["Germany"].extend(["Munich", "Hamburg", "Frankfurt"])
ALIASES["Sudan"].extend(["RSF", "Kordofan"])


def build_country_patterns() -> dict[str, re.Pattern]:
    names: dict[str, set[str]] = {}
    for c in pycountry.countries:
        display = DISPLAY.get(c.name, getattr(c, "common_name", None) or c.name)
        if "," in display:            # skip leftover long official names
            continue
        names.setdefault(display, set()).add(display)
        if hasattr(c, "common_name"):
            names[display].add(c.common_name)
    for country, words in ALIASES.items():
        names.setdefault(country, set()).update(words)
    # "Georgia" alone is usually the US state in this data: keep only Tbilisi for the country.
    names["Georgia"] = {"Tbilisi"}
    patterns = {}
    for country, words in names.items():
        alt = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
        patterns[country] = re.compile(rf"(?<![\w.])(?:{alt})(?![\w])")
    return patterns


PATTERNS = build_country_patterns()


def to_country(text: str) -> str | None:
    for country, pattern in PATTERNS.items():
        if pattern.fullmatch(text.strip()):
            return country
    return None


def analyse(nlp, titles: list[str]) -> pd.DataFrame:
    rows = []
    for title, doc in zip(titles, nlp.pipe(titles, batch_size=256)):
        spacy_countries, actors = set(), set()
        for ent in doc.ents:
            if ent.label_ in ("GPE", "NORP"):
                country = to_country(ent.text)
                if country:
                    spacy_countries.add(country)
                elif ent.label_ == "NORP":
                    actors.add(ent.text)
            elif ent.label_ in ("ORG", "PERSON") and not to_country(ent.text):
                actors.add(ent.text)
        list_countries = {c for c, p in PATTERNS.items() if p.search(title)}
        rows.append({
            "countries_spacy": ";".join(sorted(spacy_countries)),
            "countries": ";".join(sorted(spacy_countries | list_countries)),
            "actors": ";".join(sorted(actors)),
        })
    return pd.DataFrame(rows)


def run_all() -> None:
    nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
    src = PRED_A_FILE if PRED_A_FILE.exists() else CLEAN_FILE
    df = pd.read_csv(src)
    print(f"Finding countries and actors in {len(df)} headlines ...")
    df = pd.concat([df.reset_index(drop=True), analyse(nlp, df["title"].tolist())], axis=1)
    df.to_csv(OUT_FILE, index=False, encoding="utf-8")

    def share(frame, col):
        return round((frame[col].fillna("") != "").mean(), 3)

    conflict = df[df["label_a"] != "not_conflict"] if "label_a" in df else df
    top = conflict["countries"].fillna("").str.split(";").explode()
    top = top[top != ""].value_counts().head(15)
    actors = conflict["actors"].fillna("").str.split(";").explode()
    actors = actors[actors != ""].value_counts().head(15)
    summary = {
        "headlines": len(df),
        "conflict_headlines_model_a": len(conflict),
        "with_country_spacy_only_all": share(df, "countries_spacy"),
        "with_country_spacy_plus_list_all": share(df, "countries"),
        "with_country_spacy_only_conflict": share(conflict, "countries_spacy"),
        "with_country_spacy_plus_list_conflict": share(conflict, "countries"),
        "top_countries_conflict": top.to_dict(),
        "top_actors_conflict": actors.to_dict(),
    }
    SUMMARY_FILE.parent.mkdir(exist_ok=True)
    SUMMARY_FILE.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nHeadlines with at least one country:")
    print(f"  all headlines      spaCy only {summary['with_country_spacy_only_all']:.0%}   "
          f"spaCy + list {summary['with_country_spacy_plus_list_all']:.0%}")
    print(f"  conflict headlines spaCy only {summary['with_country_spacy_only_conflict']:.0%}   "
          f"spaCy + list {summary['with_country_spacy_plus_list_conflict']:.0%}   ({len(conflict)} headlines, model A)")
    print("\nTop 15 countries in conflict headlines:")
    print(top.to_string())
    print("\nTop 15 actors in conflict headlines:")
    print(actors.to_string())
    print(f"\nSaved {OUT_FILE.relative_to(ROOT)} and {SUMMARY_FILE.relative_to(ROOT)}")


def run_check(n: int = 30) -> None:
    df = pd.read_csv(OUT_FILE)
    if "label_a" in df:
        df = df[df["label_a"] != "not_conflict"]
    sample = df.sample(n, random_state=7)
    print("For each headline: are the countries found correct and complete?")
    print("  y = yes: every country the headline is about is listed, nothing extra")
    print("      (also y when no country is named and the list says (none))")
    print("  p = partly: one country missing or one extra")
    print("  n = no: wrong countries, or two or more missing")
    print("  q = stop\n")
    rows = []
    for i, (_, r) in enumerate(sample.iterrows(), start=1):
        print(f"[{i}/{n}] {r['title']}")
        print(f"        countries found: {r['countries'] if isinstance(r['countries'], str) else '(none)'}")
        answer = ""
        while answer not in ("y", "p", "n", "q"):
            answer = input("        correct? ").strip().lower()
        if answer == "q":
            break
        rows.append({"id": r["id"], "title": r["title"], "countries": r["countries"], "check": answer})
    if not rows:
        return
    check = pd.DataFrame(rows)
    check.to_csv(CHECK_FILE, index=False, encoding="utf-8")
    counts = check["check"].value_counts()
    print(f"\nChecked {len(check)}: correct {counts.get('y', 0)}, partly {counts.get('p', 0)}, "
          f"wrong {counts.get('n', 0)}  ->  fully correct {counts.get('y', 0) / len(check):.0%}")
    print(f"Saved {CHECK_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    run_check() if args.check else run_all()
