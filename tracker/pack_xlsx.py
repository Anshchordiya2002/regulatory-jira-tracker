"""Excel workbook behind the one-page PDF: every list, filterable."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import List, Sequence

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import AUTHOR, checks, metrics
from .model import Item, PRIORITIES, RISK_CATEGORIES, STATUSES

HEAD = PatternFill("solid", fgColor="0E3D7E")
FILL = {"At risk": "F8D7D7", "In testing": "FDEFC8", "Ready": "D3F0D7"}


def _sheet(wb: Workbook, title: str, note: str, header: Sequence[str], rows: List[Sequence], widths: Sequence[int]):
    ws = wb.create_sheet(title)
    ws["A1"], ws["A2"] = title, note
    ws["A1"].font, ws["A2"].font = Font(bold=True, size=14), Font(color="666666")
    ws.append([])
    ws.append(list(header))
    for cell in ws[4]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), HEAD
        cell.alignment = Alignment(vertical="center")
    for row in rows:
        ws.append(list(row))
    for row in ws.iter_rows(min_row=5):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if isinstance(cell.value, date):
                cell.number_format = "dd mmm yyyy"
    for k, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(k)].width = width
    ws.freeze_panes = "A5"
    if rows:
        ws.auto_filter.ref = f"A4:{get_column_letter(len(header))}{4 + len(rows)}"
    return ws


def _summary(wb: Workbook, items: List[Item], as_of: date) -> None:
    ws = wb.active
    ws.title = "Summary"
    h = metrics.headline(items, as_of)
    findings = checks.check_all(items)
    ws.append(["Regulatory reporting: JIRA status"])
    ws.append([f"Two weeks to {as_of:%d %B %Y}. Sample data for practice."])
    ws["A1"].font, ws["A2"].font = Font(bold=True, size=14), Font(color="666666")

    def block(title: str, rows: List[Sequence]) -> None:
        ws.append([])
        ws.append([title])
        ws.cell(ws.max_row, 1).font = Font(bold=True, size=12)
        for row in rows:
            ws.append(list(row))

    block("Headline numbers", [
        ("Open items", h["open"]), ("Opened in last 14 days", h["opened"]), ("Closed in last 14 days", h["closed"]),
        ("Open over 60 days", h["aged"]), ("Blocked", h["blocked"]), ("Past due date", h["past_due"]),
        ("Open on the Compliance list", h["compliance"]), ("Records that need fixing", len({f.key for f in findings}))])
    status, priority, risk = (metrics.count_by(items, a) for a in ("status", "priority", "risk_category"))
    block("Open items by status", [(s, status[s]) for s in STATUSES if s != "Done"])
    block("Open items by priority", [(p, priority[p]) for p in PRIORITIES])
    block("Open items by risk category", [(r, risk[r]) for r in RISK_CATEGORIES + ["(blank)"]])
    block("Record checks", [(f"{c}  {text}", sum(f.check == c for f in findings)) for c, text in checks.CHECKS.items()])
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 62, 12


def build(items: List[Item], path: Path, as_of: date) -> None:
    wb = Workbook()
    wb.properties.creator = wb.properties.lastModifiedBy = AUTHOR
    _summary(wb, items, as_of)
    open_items = [i for i in items if i.is_open]

    name, day, view = metrics.release_view(items, as_of)
    ws = _sheet(wb, "Release readiness", f"{name}, {day:%d %B %Y}. At risk means blocked, or not yet in testing.",
                ["Item", "Readiness", "Summary", "Priority", "Status", "Owner", "Due", "Blocked by"],
                [(i.key, r, i.summary, i.priority, i.status, i.owner, i.due, i.blocked_by) for i, r in view],
                [10, 12, 62, 10, 18, 22, 13, 40])
    for row in ws.iter_rows(min_row=5, min_col=2, max_col=2):
        row[0].fill = PatternFill("solid", fgColor=FILL[row[0].value])

    table = metrics.ageing(items, as_of)
    ws = _sheet(wb, "Ageing", "Open items by age. The list below the table is oldest first.",
                ["Age", *PRIORITIES, "Total"], [(b, *(r[p] for p in PRIORITIES), sum(r.values())) for b, r in table.items()],
                [18, 12, 60, 12, 18, 22, 13])
    ws.auto_filter.ref = None
    ws.append([])
    ws.append(["Item", "Days open", "Summary", "Priority", "Status", "Owner", "Due"])
    for cell in ws[ws.max_row]:
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), HEAD
    for i in sorted(open_items, key=lambda i: i.created):
        ws.append([i.key, i.age(as_of), i.summary, i.priority, i.status, i.owner, i.due])
        ws.cell(ws.max_row, 7).number_format = "dd mmm yyyy"

    blocked = sorted((i for i in open_items if i.is_blocked), key=lambda i: i.blocked_since or as_of)
    _sheet(wb, "Blockers", "Longest blocked first.", ["Item", "Days blocked", "Blocked by", "Summary", "Priority", "Owner", "Release"],
           [(i.key, (as_of - i.blocked_since).days if i.blocked_since else None, i.blocked_by, i.summary, i.priority,
             i.owner, i.release) for i in blocked], [10, 13, 42, 62, 10, 22, 14])

    _sheet(wb, "Escalations", "Items that need a decision, most serious first.",
           ["Item", "Summary", "Priority", "Owner", "Why it is here", "Ask"],
           [(e.item.key, e.item.summary, e.item.priority, e.item.owner, "; ".join(e.reasons), e.ask)
            for e in metrics.escalations(items, as_of)], [10, 56, 10, 22, 62, 46])

    by_key = {i.key: i for i in items}
    _sheet(wb, "Record checks", "Open records that are missing something or look wrong. A person decides, the check only flags.",
           ["Item", "Check", "Rule", "What is wrong", "Summary", "Owner"],
           [(f.key, f.check, checks.CHECKS[f.check], f.detail, by_key[f.key].summary, by_key[f.key].owner)
            for f in sorted(checks.check_all(items), key=lambda f: f.check)], [10, 8, 46, 52, 60, 22])

    _sheet(wb, "Compliance list", "Monthly priority items to confirm with Compliance.",
           ["Item", "Summary", "Risk category", "Priority", "Status", "Owner", "Due", "Release"],
           [(i.key, i.summary, i.risk_category, i.priority, i.status, i.owner, i.due, i.release)
            for i in open_items if i.on_compliance_list], [10, 62, 16, 10, 18, 22, 13, 14])

    _sheet(wb, "All open items", "Everything still open.",
           ["Item", "Type", "Summary", "Risk category", "Priority", "Status", "Owner", "Raised", "Days open", "Due", "Release"],
           [(i.key, i.work_type, i.summary, i.risk_category, i.priority, i.status, i.owner, i.created, i.age(as_of),
             i.due, i.release) for i in open_items], [10, 9, 62, 16, 10, 18, 22, 13, 11, 13, 14])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
