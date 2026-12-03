"""One JIRA work item, and the fixed lists the backlog uses."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import List, Optional

STATUSES = ["To Do", "In Progress", "In Testing", "Ready for Release", "Done"]
PRIORITIES = ["Highest", "High", "Medium", "Low"]

# Risk categories. The first three mean a report is missing, wrong or late, so they matter most.
RISK_CATEGORIES = ["Completeness", "Accuracy", "Timeliness", "Control", "Rule change", "Efficiency"]
REPORTING_ERRORS = {"Completeness", "Accuracy", "Timeliness"}

COMPLIANCE_LABEL = "compliance-priority"   # on the monthly priority list agreed with Compliance
BLOCKED_LABEL = "blocked"


@dataclass
class Item:
    key: str
    summary: str
    work_type: str                 # Bug, Story or Task
    status: str
    priority: str
    risk_category: str
    owner: str
    created: date
    updated: date
    due: Optional[date] = None
    resolved: Optional[date] = None
    release: str = ""
    labels: List[str] = field(default_factory=list)
    blocked_by: str = ""
    blocked_since: Optional[date] = None
    description: str = ""

    @property
    def is_open(self) -> bool:
        return self.status != "Done"

    @property
    def is_blocked(self) -> bool:
        return self.is_open and BLOCKED_LABEL in self.labels

    @property
    def on_compliance_list(self) -> bool:
        return COMPLIANCE_LABEL in self.labels

    def age(self, as_of: date) -> int:
        """Days since the item was raised."""
        return (as_of - self.created).days


def release_date(year: int, month: int) -> date:
    """Monthly release day: the second Saturday."""
    first = date(year, month, 1)
    return first + timedelta(days=(5 - first.weekday()) % 7 + 7)


def release_name(day: date) -> str:
    return f"REG {day:%Y.%m}"


def next_releases(as_of: date, n: int = 3) -> List[date]:
    """The next n release days on or after as_of."""
    out, y, m = [], as_of.year, as_of.month
    while len(out) < n:
        d = release_date(y, m)
        if d >= as_of:
            out.append(d)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out
