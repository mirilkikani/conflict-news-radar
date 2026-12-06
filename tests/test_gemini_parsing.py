from classifier_b import parse_answer


def test_valid_answer():
    text = '[{"n": 1, "label": "protest"}, {"n": 2, "label": "diplomacy"}]'
    assert parse_answer(text, 2) == ["protest", "diplomacy"]


def test_unknown_label_and_missing_row_become_invalid():
    text = '[{"n": 1, "label": "war"}]'
    assert parse_answer(text, 2) == ["invalid", "invalid"]


def test_wrapped_answer_is_accepted():
    text = '{"labels": [{"n": 1, "label": "Armed_Violence"}]}'
    assert parse_answer(text, 1) == ["armed_violence"]


def test_broken_json_gives_invalid():
    assert parse_answer("sorry, I cannot", 3) == ["invalid"] * 3
