"""The numbers for the status pack: volumes, ageing, blockers, release readiness, escalations."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List, Tuple

from .model import Item, PRIORITIES, REPORTING_ERRORS, next_releases, release_name

AGE_BANDS = ["0 to 30 days", "31 to 60 days", "61 to 90 days", "Over 90 days"]
FORTNIGHT = 14

# Escalation limits
AGED_DAYS = 60          # a High or Highest item open longer than this
BLOCKED_DAYS = 14       # any item blocked longer than this


def age_band(days: int) -> str:
    return AGE_BANDS[0 if days <= 30 else 1 if days <= 60 else 2 if days <= 90 else 3]


def headline(items: List[Item], as_of: date) -> Dict[str, int]:
    start = as_of - timedelta(days=FORTNIGHT)
    open_items = [i for i in items if i.is_open]
    opened = sum(i.created > start for i in items)
    closed = sum(i.resolved is not None and i.resolved > start for i in items)
    return {
        "open": len(open_items),
        "opened": opened,
        "closed": closed,
        "change": opened - closed,
        "aged": sum(i.age(as_of) > AGED_DAYS for i in open_items),
        "blocked": sum(i.is_blocked for i in open_items),
        "past_due": sum(i.due is not None and i.due < as_of for i in open_items),
        "compliance": sum(i.on_compliance_list for i in open_items),
    }


def count_by(items: List[Item], attr: str) -> Counter:
    return Counter(getattr(i, attr) or "(blank)" for i in items if i.is_open)


def ageing(items: List[Item], as_of: date) -> Dict[str, Dict[str, int]]:
    """Open items by age band, split by priority."""
    table = {b: {p: 0 for p in PRIORITIES} for b in AGE_BANDS}
    for i in items:
        if i.is_open:
            table[age_band(i.age(as_of))][i.priority] += 1
    return table


def monthly_flow(items: List[Item], as_of: date, months: int = 6) -> List[Tuple[str, int, int]]:
    """(month, opened, closed) for the last complete months."""
    out, y, m = [], as_of.year, as_of.month
    for _ in range(months):
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
        opened = sum((i.created.year, i.created.month) == (y, m) for i in items)
        closed = sum(i.resolved is not None and (i.resolved.year, i.resolved.month) == (y, m) for i in items)
        out.append((date(y, m, 1).strftime("%b"), opened, closed))
    return out[::-1]


def readiness(item: Item) -> str:
    """Where an item stands for the next release."""
    if item.status in ("Ready for Release", "Done"):
        return "Ready"
    if item.status == "In Testing" and not item.is_blocked:
        return "In testing"
    return "At risk"


def release_view(items: List[Item], as_of: date) -> Tuple[str, date, List[Tuple[Item, str]]]:
    """Every item booked to the next release, worst first."""
    day = next_releases(as_of, 1)[0]
    name = release_name(day)
    order = {"At risk": 0, "In testing": 1, "Ready": 2}
    rows = [(i, readiness(i)) for i in items if i.release == name]
    rows.sort(key=lambda r: (order[r[1]], PRIORITIES.index(r[0].priority), r[0].created))
    return name, day, rows


@dataclass
class Escalation:
    item: Item
    reasons: List[str]
    ask: str

    @property
    def rank(self) -> Tuple[int, bool, int]:
        """Highest priority first, then reporting errors, then the item with most wrong."""
        return (PRIORITIES.index(self.item.priority), self.item.risk_category not in REPORTING_ERRORS, -len(self.reasons))


def escalations(items: List[Item], as_of: date) -> List[Escalation]:
    """Items that need a decision, with the reason and what is being asked for."""
    release = release_name(next_releases(as_of, 1)[0])
    out = []
    for i in items:
        if not i.is_open:
            continue
        reasons, asks = [], []
        at_risk = i.release == release and readiness(i) == "At risk"
        if i.is_blocked and i.blocked_since:
            days = (as_of - i.blocked_since).days
            if days > BLOCKED_DAYS or at_risk:
                reasons.append(f"blocked {days} days, {i.blocked_by[0].lower()}{i.blocked_by[1:]}")
                asks.append("name someone to clear the blocker" + (f", or move it out of {release}" if at_risk else ""))
        if at_risk:
            reasons.append(f"in {release} but still {i.status}")
            asks.append("confirm it will make the date, or move it to the next release")
        if i.on_compliance_list and i.due and i.due < as_of:
            reasons.append(f"Compliance priority, {(as_of - i.due).days} days past due")
            asks.append("agree a new date with Compliance")
        # a High item that is only old is normal, so mention its age only when something else is wrong too
        if i.age(as_of) > AGED_DAYS and (i.priority == "Highest" or (i.priority == "High" and reasons)):
            reasons.append(f"open {i.age(as_of)} days")
            asks.append("keep the priority, or lower it with a reason")
        if reasons:
            out.append(Escalation(i, reasons, asks[0]))
    return sorted(out, key=lambda e: (e.rank, e.item.created))
