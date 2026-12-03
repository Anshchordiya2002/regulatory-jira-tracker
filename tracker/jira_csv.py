"""Read a JIRA CSV export, and write a CSV that JIRA's importer accepts."""
from __future__ import annotations

import csv
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional

from .model import Item

COLUMNS = ["Reference", "Summary", "Work type", "Status", "Priority", "Risk category", "Owner", "Created", "Updated",
           "Due date", "Resolved", "Fix version", "Labels", "Labels", "Blocked by", "Blocked since", "Description"]

# JIRA's own export names some columns differently, and wraps custom fields in "Custom field (...)"
ALIASES = {
    "key": ["reference", "work item key", "issue key", "key"],
    "summary": ["summary"], "work_type": ["work type", "issue type"], "status": ["status"], "priority": ["priority"],
    "risk_category": ["risk category"], "owner": ["owner"], "created": ["created"], "updated": ["updated"],
    "due": ["due date"], "resolved": ["resolved"], "release": ["fix version", "fix versions"], "labels": ["labels"],
    "blocked_by": ["blocked by"], "blocked_since": ["blocked since"], "description": ["description"],
}
DATE_FORMATS = ["%Y-%m-%d", "%Y-%m-%d %H:%M", "%d/%b/%y %I:%M %p", "%d/%b/%y", "%d/%m/%Y %H:%M", "%d/%m/%Y"]


def parse_date(text: str) -> Optional[date]:
    text = text.strip()
    if not text:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"date not understood: {text!r}")


def _column_map(header: List[str]) -> Dict[str, List[int]]:
    names = [h.strip().lower() for h in header]
    names = [n[len("custom field ("):-1] if n.startswith("custom field (") else n for n in names]
    found = {f: [i for i, n in enumerate(names) if n in aliases] for f, aliases in ALIASES.items()}
    missing = [f for f in ("summary", "status", "priority", "created") if not found[f]]
    if missing:
        raise ValueError(f"the CSV has no column for: {', '.join(missing)}")
    return found


def read(path: Path) -> List[Item]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    cols = _column_map(rows[0])
    items = []
    for n, row in enumerate(rows[1:], 1):
        if not any(cell.strip() for cell in row):
            continue

        def get(name: str) -> str:
            # the first filled column wins, so "Reference" is used before JIRA's own key
            return next((row[i].strip() for i in cols[name] if i < len(row) and row[i].strip()), "")

        created = parse_date(get("created"))
        items.append(Item(
            key=get("key") or f"row {n}", summary=get("summary"), work_type=get("work_type"), status=get("status"),
            priority=get("priority"), risk_category=get("risk_category"), owner=get("owner"), created=created,
            updated=parse_date(get("updated")) or created, due=parse_date(get("due")),
            resolved=parse_date(get("resolved")), release=get("release"),
            labels=[row[i].strip() for i in cols["labels"] if i < len(row) and row[i].strip()],
            blocked_by=get("blocked_by"), blocked_since=parse_date(get("blocked_since")),
            description=get("description")))
    return items


def write(items: List[Item], path: Path) -> None:
    def day(d: Optional[date]) -> str:
        return d.isoformat() if d else ""

    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for i in items:
            labels = (i.labels + ["", ""])[:2]
            w.writerow([i.key, i.summary, i.work_type, i.status, i.priority, i.risk_category, i.owner, day(i.created),
                        day(i.updated), day(i.due), day(i.resolved), i.release, *labels, i.blocked_by,
                        day(i.blocked_since), i.description])
