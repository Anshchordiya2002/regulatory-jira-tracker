"""Make a sample backlog of regulatory reporting changes.

Everything here is invented for practice. The rule names are real, the items are not, and
nothing comes from any firm. Errors are planted on purpose so the record checks can be tested:
the clean backlog must raise nothing, and every planted error must be caught.
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Dict, List, Tuple

from .model import (BLOCKED_LABEL, COMPLIANCE_LABEL, Item, REPORTING_ERRORS, next_releases,
                    release_date, release_name)

AS_OF = date(2026, 12, 4)

DERIVATIVES = ["FX forwards", "interest rate swaps", "credit default swaps", "equity swaps", "cross-currency swaps"]
CASH = ["corporate bonds", "government bonds", "equities"]
FINANCING = ["repos", "securities loans"]
PRODUCTS = {"UK EMIR": DERIVATIVES, "EU EMIR": DERIVATIVES, "CFTC": DERIVATIVES, "CSA": DERIVATIVES,
            "UK MiFIR": CASH, "EU MiFIR": CASH, "SFTR": FINANCING}
DERIVATIVE_RULES = ["UK EMIR", "EU EMIR", "CFTC", "CSA"]
REPOSITORY_RULES = ["UK EMIR", "EU EMIR", "CSA", "SFTR"]
ALL_RULES = list(PRODUCTS)

# (risk category, rules it can apply to, summary, impact)
TEMPLATES = [
    ("Completeness", ALL_RULES, "{p} booked after 18:00 missing from the daily file", "Trades are not reported until the next run picks them up"),
    ("Completeness", REPOSITORY_RULES, "early terminations of {p} not sent to the trade repository", "Closed trades still show as live at the repository"),
    ("Completeness", ALL_RULES, "duplicate reports sent for amended {p}", "The same trade is counted twice by the regulator"),
    ("Completeness", ALL_RULES, "branch trades in {p} excluded by the eligibility rule", "A group of reportable trades never reaches the regulator"),
    ("Accuracy", ALL_RULES, "wrong notional currency on {p}", "Trade size is misstated in accepted reports"),
    ("Accuracy", ALL_RULES, "buyer and seller reversed on {p}", "Direction of the trade is misreported"),
    ("Accuracy", ALL_RULES, "expired LEI sent for counterparties on {p}", "Reports are rejected and need manual repair"),
    ("Accuracy", DERIVATIVE_RULES, "product identifier does not match the trade booked for {p}", "Reports fail matching with the other side"),
    ("Accuracy", REPOSITORY_RULES, "maturity date shown as the settlement date on {p}", "Term of the trade is misreported"),
    ("Timeliness", ALL_RULES, "late reports for {p} when the overnight batch overruns", "Reports arrive after the regulatory deadline"),
    ("Timeliness", ALL_RULES, "deadline missed for {p} booked in another time zone", "A daily set of reports arrives one day late"),
    ("Control", ALL_RULES, "no reconciliation between the trade store and accepted {p} reports", "A missed trade would not be noticed"),
    ("Control", ALL_RULES, "rejection alert for {p} does not reach the operations inbox", "Rejected reports wait until someone looks for them"),
    ("Control", ALL_RULES, "add a check on {p} booked against {p} reported", "Volume drops are only found by hand"),
    ("Control", REPOSITORY_RULES, "matching breaks not split by cause for {p}", "Repeat causes cannot be seen or fixed"),
    ("Rule change", ["UK MiFIR"], "map the new field list in FCA PS26/15 to current data for {p}", "Build cannot be sized without the gap analysis"),
    ("Rule change", ALL_RULES, "update {p} validation to the new schema version", "Reports will be rejected once the schema changes"),
    ("Rule change", ALL_RULES, "new reportable field for {p}", "Reports will be incomplete after the rule date"),
    ("Rule change", ALL_RULES, "apply revised rules on which {p} are in scope", "Trades may be reported that should not be"),
    ("Efficiency", ALL_RULES, "replace manual resubmission of {p} with a bulk tool", "Saves analyst time, no effect on what is reported"),
    ("Efficiency", ALL_RULES, "show {p} rejections by cause on one dashboard", "Saves time in the daily review"),
    ("Efficiency", ALL_RULES, "remove unused columns from the daily {p} report", "Makes the daily report easier to read"),
]
DONE_WHEN = {
    "Completeness": "every in-scope trade in a 10-day test sample is reported once",
    "Accuracy": "the field is right on every trade in a 10-day test sample",
    "Timeliness": "ten working days pass with no report after the deadline",
    "Control": "a planted break is raised to the owner within one hour",
    "Rule change": "test reports are accepted against the new rules",
    "Efficiency": "the team confirms the saving after two weeks of use",
}
OWNERS = {
    "Completeness": ["Trade Capture Tech", "Reporting Tech"], "Accuracy": ["Reference Data", "Reporting Tech"],
    "Timeliness": ["Reporting Tech", "Batch Support"], "Control": ["Reporting Operations", "Reporting Tech"],
    "Rule change": ["Reporting Tech", "Compliance"], "Efficiency": ["Reporting Operations", "Reporting Tech"],
}
# chance of each priority by category (Highest, High, Medium, Low)
PRIORITY_MIX = {
    "Completeness": (30, 45, 25, 0), "Accuracy": (10, 45, 45, 0), "Timeliness": (25, 45, 30, 0),
    "Control": (0, 35, 50, 15), "Rule change": (5, 45, 50, 0), "Efficiency": (0, 0, 35, 65),
}
DAYS_TO_FIX = {"Highest": 42, "High": 62, "Medium": 88, "Low": 120}      # typical
DUE_DAYS = {"Highest": 45, "High": 75, "Medium": 120}
BLOCKERS = {
    "Completeness": ["Upstream booking fix not scheduled", "Waiting for an external test slot"],
    "Accuracy": ["Counterparty data not loaded in the test system", "Upstream booking fix not scheduled"],
    "Timeliness": ["Batch change not approved", "Test system down"],
    "Control": ["Alert routing change not approved", "Test system down"],
    "Rule change": ["Compliance ruling needed on scope", "Vendor release delayed"],
    "Efficiency": ["No developer assigned", "Vendor release delayed"],
}


def _description(summary: str, impact: str, category: str) -> str:
    issue = summary.split(": ", 1)[1]
    return f"Issue: {issue[0].upper()}{issue[1:]}.\nImpact: {impact}.\nDone when: {DONE_WHEN[category]}."


def clean_backlog(n: int = 120, seed: int = 5, as_of: date = AS_OF) -> List[Item]:
    """A backlog where every open record passes every check."""
    rng = random.Random(seed)
    releases = next_releases(as_of, 3)
    pool = [(cat, rule, text.format(p=p), impact) for cat, rules, text, impact in TEMPLATES
            for rule in rules for p in PRODUCTS[rule]]
    rng.shuffle(pool)
    # keep the mix of categories sensible instead of whatever the shuffle gives
    share = {"Completeness": 0.17, "Accuracy": 0.25, "Timeliness": 0.10, "Control": 0.18, "Rule change": 0.16, "Efficiency": 0.14}
    picked = []
    for cat, part in share.items():
        picked += [row for row in pool if row[0] == cat][:round(n * part)]
    rng.shuffle(picked)
    created = sorted(as_of - timedelta(days=rng.randint(1, 245)) for _ in picked)

    items = []
    for i, ((cat, rule, text, impact), born) in enumerate(zip(picked, created), 1):
        summary = f"{rule}: {text}"
        priority = rng.choices(["Highest", "High", "Medium", "Low"], PRIORITY_MIX[cat])[0]
        days = max(6, int(rng.lognormvariate(0, 0.55) * DAYS_TO_FIX[priority]))
        finish, done = born + timedelta(days=days), born + timedelta(days=days) <= as_of
        progress = (as_of - born).days / days
        status = ("Done" if done else "Ready for Release" if progress > 0.88 else "In Testing" if progress > 0.66
                  else "In Progress" if progress > 0.30 else "To Do")
        if done:
            release = release_name(release_date(finish.year, finish.month))
        elif status in ("Ready for Release", "In Testing"):
            release = release_name(releases[0])
        elif status == "In Progress":
            release = release_name(releases[rng.choices([0, 1, 2], [20, 50, 30])[0]])
        else:
            release = release_name(releases[2]) if rng.random() < 0.4 else ""
        items.append(Item(
            key=f"RRC-{i}", summary=summary,
            work_type="Bug" if cat in REPORTING_ERRORS else "Story" if cat in ("Rule change", "Efficiency") else "Task",
            status=status, priority=priority, risk_category=cat, owner=rng.choice(OWNERS[cat]), created=born,
            updated=finish if done else max(born, as_of - timedelta(days=rng.choice([1, 2, 3, 5, 8, 12, 20, 34]))),
            due=born + timedelta(days=DUE_DAYS[priority]) if priority in DUE_DAYS else None,
            resolved=finish if done else None, release=release,
            description=_description(summary, impact, cat)))

    open_items = [i for i in items if i.is_open]
    serious = [i for i in open_items if i.priority in ("Highest", "High") and i.risk_category != "Control"]
    for item in rng.sample(serious, min(12, len(serious))):
        item.labels.append(COMPLIANCE_LABEL)
        item.release = item.release or release_name(releases[1])
    moving = [i for i in open_items if i.status in ("To Do", "In Progress", "In Testing") and i.priority != "Low"]
    for item in rng.sample(moving, min(8, len(moving))):
        item.labels.append(BLOCKED_LABEL)
        item.blocked_by = rng.choice(BLOCKERS[item.risk_category])
        item.blocked_since = max(item.created, as_of - timedelta(days=rng.randint(4, 38)))
    return items


def plant_errors(items: List[Item], per_check: int = 3, seed: int = 5) -> Dict[str, str]:
    """Break some records on purpose. Returns {item key: check that should catch it}."""
    rng = random.Random(seed)
    planted: Dict[str, str] = {}

    def pick(test) -> List[Item]:
        free = [i for i in items if i.is_open and i.key not in planted and test(i)]
        return rng.sample(free, per_check)

    for i in pick(lambda i: i.on_compliance_list):
        i.release, planted[i.key] = "", "R6"
    for i in pick(lambda i: i.priority in ("Highest", "High")):
        i.due, planted[i.key] = None, "R4"
    for i in pick(lambda i: i.risk_category in REPORTING_ERRORS and i.priority == "Medium"):
        i.priority, planted[i.key] = "Low", "R7"
    for i in pick(lambda i: i.priority != "Low"):
        wrong = [c for c in ("Accuracy", "Control", "Efficiency") if c != i.risk_category]
        i.risk_category, planted[i.key] = rng.choice(wrong), "R2"
    for i in pick(lambda i: True):
        i.risk_category, planted[i.key] = "", "R1"
    for i in pick(lambda i: True):
        i.owner, planted[i.key] = "", "R3"
    for i in pick(lambda i: True):
        i.description, planted[i.key] = "Please fix, see email.", "R5"
    return planted


def sample_backlog(n: int = 120, seed: int = 5, as_of: date = AS_OF) -> Tuple[List[Item], Dict[str, str]]:
    items = clean_backlog(n, seed, as_of)
    return items, plant_errors(items, seed=seed)
