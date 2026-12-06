from risk_index import severity


def test_not_conflict_is_always_zero():
    assert severity("Six killed in road crash", "not_conflict") == 0


def test_base_points_per_label():
    assert severity("Leaders meet in Doha", "diplomacy") == 1
    assert severity("Workers strike in Paris", "protest") == 2
    assert severity("Army warns neighbours", "threat_coercion") == 3


def test_attack_with_deaths_and_weapons():
    # 5 base + 2 killed + 1 (10+ dead) + 1 drone
    assert severity("14 Sudanese civilians killed in drone strikes", "armed_violence") == 9


def test_injured_adds_one_point():
    assert severity("Police, protesters clash, several officers injured", "protest") == 3


def test_score_is_capped_at_ten():
    # 5 + 2 killed + 1 (10+) + 1 (100+) + 1 wounded + 1 missile = 11 -> capped at 10
    title = "Missile attack: 500 killed, 1,000 wounded"
    assert severity(title, "armed_violence") == 10


def test_known_limit_number_after_kills_is_not_counted():
    # "kills 500" (number after the verb) gets no extra points for the number of dead.
    assert severity("Missile attack kills 500", "armed_violence") == 8
