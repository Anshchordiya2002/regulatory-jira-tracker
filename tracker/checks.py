"""Record checks: does each open item hold what people need to prioritise and govern it?"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, Optional

from .model import Item, REPORTING_ERRORS

CHECKS = {
    "R1": "Risk category is set",
    "R2": "Risk category fits the problem",
    "R3": "Owner is named",
    "R4": "High and Highest items have a due date",
    "R5": "Description gives the issue, impact and acceptance test",
    "R6": "Compliance priorities are booked to a release",
    "R7": "Reporting errors are not rated Low",
}

# Words in the summary that point to a category. Deliberately simple, so a person can see why
# an item was flagged and overrule it.
CATEGORY_WORDS = {
    "Completeness": ["missing from", "not sent", "duplicate", "excluded", "reported twice"],
    "Accuracy": ["wrong", "reversed", "expired", "does not match", "shown as"],
    "Timeliness": ["late", "deadline missed"],
    "Control": ["reconciliation", "alert", "add a check", "breaks not"],
    "Rule change": ["new field list", "new schema", "new reportable field", "revised rules"],
    "Efficiency": ["replace manual", "one dashboard", "unused columns"],
}
DESCRIPTION_PARTS = ["Issue:", "Impact:", "Done when:"]


@dataclass
class Finding:
    key: str
    check: str
    detail: str


def expected_category(summary: str) -> Optional[str]:
    """The category the summary points to, or None if no word matches."""
    text = summary.lower()
    for category, words in CATEGORY_WORDS.items():
        if any(re.search(rf"\b{re.escape(w)}\b", text) for w in words):
            return category
    return None


def missing_parts(description: str) -> List[str]:
    """Parts of the description that are absent or say almost nothing."""
    missing = []
    for part in DESCRIPTION_PARTS:
        m = re.search(re.escape(part) + r"\s*(.*?)(?=\n|$)", description)
        if not m or len(m.group(1).strip()) < 10:
            missing.append(part.rstrip(":"))
    return missing


def check_item(item: Item) -> List[Finding]:
    found = []

    def flag(check: str, detail: str) -> None:
        found.append(Finding(item.key, check, detail))

    if not item.risk_category:
        flag("R1", f"no risk category, summary suggests {expected_category(item.summary) or 'a manual review'}")
    else:
        expected = expected_category(item.summary)
        if expected and expected != item.risk_category:
            flag("R2", f"set to {item.risk_category}, summary suggests {expected}")
    if not item.owner:
        flag("R3", "no owner")
    if item.priority in ("Highest", "High") and item.due is None:
        flag("R4", f"{item.priority} priority with no due date")
    gaps = missing_parts(item.description)
    if gaps:
        flag("R5", "missing " + ", ".join(gaps).lower())
    if item.on_compliance_list and not item.release:
        flag("R6", "on the Compliance list but not in a release")
    if item.risk_category in REPORTING_ERRORS and item.priority == "Low":
        flag("R7", f"{item.risk_category} issue rated Low")
    return found


def check_all(items: Iterable[Item]) -> List[Finding]:
    """Findings for every open item. Closed items are left alone."""
    return [f for item in items if item.is_open for f in check_item(item)]
