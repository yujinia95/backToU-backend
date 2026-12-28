"""Tests for the match score rules. No database needed."""

from datetime import date

from app.core.matching import COLOR_MAX_POINTS, DATE_MAX_POINTS, MatchScore


match = MatchScore()


def make_post(**changes) -> dict:
    """Return a sample post, with the given fields changed."""
    post = {
        "title": "Black wallet",
        "description": None,
        "category": "Accessories",
        "colors": ["black"],
        "brand": "Fossil",
        "location": "Library",
        "date": date(2026, 12, 1),
        "end_date": None,
    }
    return post | changes


def test_gray_and_grey_are_the_same_color():
    score = match.score_colors(make_post(colors=["Gray"]), make_post(colors=["grey"]))

    assert score == COLOR_MAX_POINTS


def test_date_score_is_full_when_overlapping_and_zero_from_14_days():
    item = make_post(date=date(2026, 12, 1), end_date=date(2026, 12, 5))
    overlapping = make_post(date=date(2026, 12, 3))
    days_apart_13 = make_post(date=date(2026, 12, 18))
    days_apart_14 = make_post(date=date(2026, 12, 19))

    assert match.score_date(item, overlapping) == DATE_MAX_POINTS
    assert match.score_date(item, days_apart_13) > 0
    assert match.score_date(item, days_apart_14) == 0
    # The order of the two posts should not matter.
    assert match.score_date(days_apart_14, item) == 0


def test_missing_brand_does_not_lower_the_score():
    score, reasons = match.score_total(make_post(), make_post(brand=None))

    assert score == 100
    assert "brand" not in reasons


def test_score_is_at_most_69_without_a_shared_location():
    # Everything else matches, so this would score 80 without the limit.
    score, reasons = match.score_total(make_post(), make_post(location="Gym"))

    assert score == 69
    assert "location" not in reasons


def test_different_category_and_different_thing_is_not_comparable():
    # Both titles say "black", but a color does not name the thing.
    umbrella = make_post(title="Black umbrella", category="Other")

    assert not match.is_comparable(make_post(), umbrella)


def test_different_category_but_same_thing_is_comparable():
    wallet_in_bags = make_post(title="Leather wallet", category="Bags")

    assert match.is_comparable(make_post(), wallet_in_bags)