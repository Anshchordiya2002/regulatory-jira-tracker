import pytest

from tracker.checks import CHECKS, check_all, expected_category
from tracker.sample import TEMPLATES, clean_backlog, sample_backlog


@pytest.mark.parametrize("seed", range(1, 11))
def test_clean_backlog_raises_nothing(seed):
    assert check_all(clean_backlog(seed=seed)) == []


@pytest.mark.parametrize("seed", range(1, 11))
def test_each_planted_error_is_caught_by_its_own_check_only(seed):
    items, planted = sample_backlog(seed=seed)
    assert len(planted) == 21 and set(planted.values()) == set(CHECKS)
    assert {(f.key, f.check) for f in check_all(items)} == set(planted.items())


def test_summary_words_point_to_the_right_category():
    for category, rules, text, _ in TEMPLATES:
        assert expected_category(f"{rules[0]}: {text.format(p='repos')}") == category


def test_unknown_wording_is_left_to_a_person():
    assert expected_category("UK EMIR: something nobody has seen before") is None


def test_closed_items_are_not_checked():
    items, planted = sample_backlog()
    for i in items:
        i.status = "Done"
    assert check_all(items) == []
