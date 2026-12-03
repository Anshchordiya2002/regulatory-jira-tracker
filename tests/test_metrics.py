from datetime import date, timedelta

import pytest

from tracker import metrics
from tracker.model import BLOCKED_LABEL, COMPLIANCE_LABEL, Item, next_releases, release_date
from tracker.sample import AS_OF, sample_backlog


def item(**kw):
    base = dict(key="T-1", summary="UK EMIR: test", work_type="Bug", status="In Progress", priority="High",
                risk_category="Accuracy", owner="Reporting Tech", created=AS_OF - timedelta(days=10), updated=AS_OF)
    base.update(kw)
    return Item(**base)


@pytest.mark.parametrize("days,band", [(0, 0), (30, 0), (31, 1), (60, 1), (61, 2), (90, 2), (91, 3)])
def test_age_band_edges(days, band):
    assert metrics.age_band(days) == metrics.AGE_BANDS[band]


def test_releases_fall_on_the_second_saturday():
    assert release_date(2026, 12) == date(2026, 12, 12)
    assert release_date(2027, 1) == date(2027, 1, 9)
    assert next_releases(date(2026, 12, 12), 1) == [date(2026, 12, 12)]
    assert next_releases(date(2026, 12, 13), 1) == [date(2027, 1, 9)]


def test_headline_movement_adds_up():
    items, _ = sample_backlog()
    h = metrics.headline(items, AS_OF)
    start = AS_OF - timedelta(days=metrics.FORTNIGHT)
    open_then = sum(i.created <= start and (i.resolved is None or i.resolved > start) for i in items)
    assert h["open"] == open_then + h["opened"] - h["closed"]


def test_ageing_table_counts_every_open_item_once():
    items, _ = sample_backlog()
    assert sum(sum(r.values()) for r in metrics.ageing(items, AS_OF).values()) == sum(i.is_open for i in items)


@pytest.mark.parametrize("status,blocked,expected", [
    ("Ready for Release", False, "Ready"), ("In Testing", False, "In testing"), ("In Testing", True, "At risk"),
    ("In Progress", False, "At risk"), ("To Do", False, "At risk")])
def test_release_readiness(status, blocked, expected):
    assert metrics.readiness(item(status=status, labels=[BLOCKED_LABEL] if blocked else [])) == expected


def test_blocked_item_escalates_after_fourteen_days_not_before():
    def blocked(days):
        return item(labels=[BLOCKED_LABEL], blocked_by="Test system down", blocked_since=AS_OF - timedelta(days=days))
    assert metrics.escalations([blocked(14)], AS_OF) == []
    assert len(metrics.escalations([blocked(15)], AS_OF)) == 1


def test_overdue_compliance_item_escalates():
    late = item(labels=[COMPLIANCE_LABEL], due=AS_OF - timedelta(days=1))
    assert metrics.escalations([late], AS_OF)[0].ask == "agree a new date with Compliance"
    assert metrics.escalations([item(due=AS_OF - timedelta(days=1))], AS_OF) == []


def test_age_alone_escalates_highest_but_not_high():
    old = AS_OF - timedelta(days=61)
    assert metrics.escalations([item(priority="High", created=old)], AS_OF) == []
    assert metrics.escalations([item(priority="Highest", created=old)], AS_OF)[0].reasons == ["open 61 days"]


def test_most_serious_escalation_comes_first():
    items, _ = sample_backlog()
    ranks = [e.rank for e in metrics.escalations(items, AS_OF)]
    assert ranks == sorted(ranks)
