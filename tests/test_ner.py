from ner_countries import PATTERNS, to_country


def found(title):
    return {c for c, p in PATTERNS.items() if p.search(title)}


def test_capital_and_nationality_map_to_country():
    assert found("Russian strikes on Kyiv kill 5") >= {"Russia", "Ukraine"}


def test_us_short_forms():
    assert "United States" in found("U.S. strikes Iran Qeshm Island")
    assert "United States" in found("US rejects Iranian claim")


def test_leaders_count_for_their_country():
    assert found("Trump, Xi and Putin plan joint meeting") == {"United States", "China", "Russia"}


def test_georgia_alone_is_not_the_country():
    assert "Georgia" not in found("Georgia voters head to the polls")


def test_no_country_in_sports_headline():
    assert found("Grizzlies win going away as Warriors finish road trip") == set()


def test_to_country_exact_name():
    assert to_country("Gaza") == "Palestine"
    assert to_country("Hockey") is None
