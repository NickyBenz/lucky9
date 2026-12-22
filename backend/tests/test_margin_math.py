from scripts.seed import DEC_FINANCIALS, NOV_FINANCIALS, verify_margin_math


def test_november_and_december_margin_math():
    assert verify_margin_math() == []


def test_november_l9_004_and_l9_007_match_spec():
    rows = {row[0]: row for row in NOV_FINANCIALS}
    assert rows["L9-004"][8] == -3310
    assert rows["L9-007"][8] == -7050
    assert rows["L9-003"][8] == 6950


def test_december_period_has_twelve_cars():
    assert len(DEC_FINANCIALS) == 12
    assert len(NOV_FINANCIALS) == 12
