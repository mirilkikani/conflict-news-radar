from clean_headlines import clean_title, fix_spacing, normalise


def test_fix_spacing_removes_gdelt_spaces():
    assert fix_spacing("Ex - Brit charged , says Dr . X") == "Ex-Brit charged, says Dr. X"


def test_fix_spacing_keeps_numbers_and_years_apart():
    assert fix_spacing("$2 , 500 bill") == "$2,500 bill"
    assert fix_spacing("November 5 , 2026") == "November 5, 2026"


def test_clean_title_removes_site_name_at_end():
    title = "Accused kin contests FIR , seeks fair probe | Ludhiana News"
    assert clean_title(title, "timesofindia.indiatimes.com") == "Accused kin contests FIR, seeks fair probe"


def test_clean_title_removes_site_name_at_start():
    title = "Bangkok Post - New releases for your streaming pleasure"
    assert clean_title(title, "bangkokpost.com") == "New releases for your streaming pleasure"


def test_clean_title_handles_missing_title():
    assert clean_title(None, "example.com") == ""


def test_normalise_makes_duplicates_equal():
    assert normalise("DWP confirms cyber attack!") == normalise("dwp confirms  cyber-attack")
