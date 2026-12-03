"""One-page PDF for the bi-weekly stakeholder call."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import List

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from . import AUTHOR, checks, metrics
from .model import Item, PRIORITIES

INK, MUTED, GRID = HexColor("#191919"), HexColor("#666666"), HexColor("#dedede")
PANEL = HexColor("#f6f7f9")
PRIORITY_COLOUR = dict(zip(PRIORITIES, map(HexColor, ["#0e3d7e", "#2370cd", "#519ced", "#84b9f3"])))
OPENED, CLOSED = HexColor("#257de0"), HexColor("#f47230")
# status colour, symbol and label always travel together, so colour is never the only signal
STATE = {"At risk": (HexColor("#dc3c3d"), "!"), "In testing": (HexColor("#fbb315"), "~"), "Ready": (HexColor("#0aac23"), "+")}

W, H = landscape(A4)
M = 30                       # page margin


def fit(text: str, font: str, size: float, width: float) -> str:
    """Shorten text to fit a width."""
    if stringWidth(text, font, size) <= width:
        return text
    while text and stringWidth(text + "...", font, size) > width:
        text = text[:-1]
    return text.rstrip() + "..."


class Page:
    def __init__(self, path: Path, title: str):
        self.c = Canvas(str(path), pagesize=landscape(A4))
        self.c.setTitle(title)
        self.c.setAuthor(AUTHOR)
        self.c.setCreator("Regulatory Reporting JIRA Tracker")

    def text(self, x, y, s, size=8.5, bold=False, colour=INK, align="left"):
        self.c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        self.c.setFillColor(colour)
        {"left": self.c.drawString, "right": self.c.drawRightString, "centre": self.c.drawCentredString}[align](x, y, s)

    def box(self, x, y, w, h, colour, radius=0.0):
        self.c.setFillColor(colour)
        if radius:
            self.c.roundRect(x, y, w, h, radius, stroke=0, fill=1)
        else:
            self.c.rect(x, y, w, h, stroke=0, fill=1)

    def line(self, x1, y1, x2, y2, colour=GRID, width=0.6):
        self.c.setStrokeColor(colour)
        self.c.setLineWidth(width)
        self.c.line(x1, y1, x2, y2)

    def swatches(self, x, y, pairs):
        for label, colour in pairs:
            self.box(x, y, 7, 7, colour, 1.5)
            self.text(x + 10, y + 0.5, label, 7.5, colour=MUTED)
            x += 18 + stringWidth(label, "Helvetica", 7.5)


def tiles(p: Page, top: float, values) -> None:
    gap, n = 8, len(values)
    w = (W - 2 * M - gap * (n - 1)) / n
    for k, (label, value, note) in enumerate(values):
        x = M + k * (w + gap)
        p.box(x, top - 50, w, 50, PANEL, 4)
        p.text(x + 9, top - 14, label, 8, colour=MUTED)
        p.text(x + 9, top - 34, str(value), 18, bold=True)
        p.text(x + 9, top - 45, note, 7, colour=MUTED)


def ageing_chart(p: Page, x: float, top: float, w: float, items: List[Item], as_of: date) -> None:
    table = metrics.ageing(items, as_of)
    p.text(x, top, "Open items by age and priority", 10, bold=True)
    p.swatches(x, top - 15, PRIORITY_COLOUR.items())
    left, right = x + 66, x + w - 22
    most = max(sum(r.values()) for r in table.values())
    y = top - 40
    for band, row in table.items():
        total, cursor = sum(row.values()), left
        p.text(left - 7, y + 4, band, 8, colour=MUTED, align="right")
        for priority in PRIORITIES:
            if row[priority]:
                seg = (right - left) * row[priority] / most
                p.box(cursor, y, seg - 1.5, 14, PRIORITY_COLOUR[priority])
                if seg > 16:
                    p.text(cursor + seg / 2, y + 4, str(row[priority]), 7.5, align="centre",
                           colour=white if priority in ("Highest", "High") else INK)
                cursor += seg
        p.text(cursor + 4, y + 3.5, str(total), 8.5, bold=True)
        y -= 21
    p.line(left - 1, top - 24, left - 1, y + 17)


def flow_chart(p: Page, x: float, top: float, w: float, items: List[Item], as_of: date) -> None:
    flow = metrics.monthly_flow(items, as_of)
    p.text(x, top, "Items opened and closed each month", 10, bold=True)
    p.swatches(x, top - 15, [("Opened", OPENED), ("Closed", CLOSED)])
    base, height = top - 108, 78
    most = max(max(o, c) for _, o, c in flow)
    slot = w / len(flow)
    p.line(x, base, x + w, base)
    for k, (month, opened, closed) in enumerate(flow):
        mid = x + slot * (k + 0.5)
        for value, colour, dx in ((opened, OPENED, -15), (closed, CLOSED, 1)):
            h = height * value / most
            p.box(mid + dx, base, 14, h, colour)
            p.text(mid + dx + 7, base + h + 3, str(value), 7.5, align="centre")
        p.text(mid, base - 11, month, 8, colour=MUTED, align="centre")


def release_table(p: Page, x: float, top: float, w: float, items: List[Item], as_of: date, rows: int = 13) -> None:
    name, day, view = metrics.release_view(items, as_of)
    counts = {s: sum(r == s for _, r in view) for s in STATE}
    p.text(x, top, f"Release {name}, {day:%-d %B}: {len(view)} items", 10, bold=True)
    cx = x
    for state, (colour, mark) in STATE.items():
        p.box(cx, top - 16, 9, 9, colour, 4.5)
        p.text(cx + 4.5, top - 14, mark, 7.5, bold=True, colour=white if state != "In testing" else INK, align="centre")
        label = f"{state}: {counts[state]}"
        p.text(cx + 13, top - 14, label, 8, colour=MUTED)
        cx += 25 + stringWidth(label, "Helvetica", 8)
    owner_x, status_x = w - 126, w - 47
    columns = [(0, "Item"), (50, "What"), (owner_x, "Owner"), (status_x, "Status")]
    y = top - 31
    for dx, label in columns:
        p.text(x + dx, y, label, 7.5, colour=MUTED)
    p.line(x, y - 4, x + w, y - 4)
    for item, state in view[:rows]:
        y -= 14.5
        colour, mark = STATE[state]
        p.box(x, y - 1, 8, 8, colour, 4)
        p.text(x + 4, y + 0.8, mark, 7, bold=True, colour=white if state != "In testing" else INK, align="centre")
        p.text(x + 11, y, item.key, 7.5)
        p.text(x + 50, y, fit(item.summary, "Helvetica", 7.5, owner_x - 56), 7.5)
        p.text(x + owner_x, y, item.owner or "No owner", 7.5, bold=not item.owner)
        p.text(x + status_x, y, "Blocked" if item.is_blocked else item.status.replace("Ready for Release", "Ready"), 7.5,
               bold=item.is_blocked)
    if len(view) > rows:
        p.text(x, y - 14, f"{len(view) - rows} more items in the workbook", 7.5, colour=MUTED)


def decisions(p: Page, x: float, top: float, w: float, items: List[Item], as_of: date, rows: int = 7) -> None:
    found = metrics.escalations(items, as_of)
    p.text(x, top, f"Decisions needed on this call ({min(rows, len(found))} of {len(found)} escalations)", 10, bold=True)
    y = top - 17
    for n, e in enumerate(found[:rows], 1):
        p.text(x, y, f"{n}.", 8.5, bold=True)
        p.text(x + 13, y, fit(f"{e.item.key}  {e.item.summary}", "Helvetica-Bold", 8, w - 13), 8, bold=True)
        why = f"{e.item.priority} priority: " + "; ".join(e.reasons[:2])
        y -= 10.5
        p.text(x + 13, y, fit(why + ".", "Helvetica", 7.5, w - 13), 7.5, colour=MUTED)
        y -= 10.5
        p.text(x + 13, y, fit(f"Ask {e.item.owner or 'the reporting lead'}: {e.ask}.", "Helvetica", 7.5, w - 13), 7.5)
        y -= 13.5


def build(items: List[Item], path: Path, as_of: date) -> None:
    h = metrics.headline(items, as_of)
    findings = checks.check_all(items)
    name, day, view = metrics.release_view(items, as_of)
    risky = sum(r == "At risk" for _, r in view)
    path.parent.mkdir(parents=True, exist_ok=True)
    p = Page(path, "Regulatory reporting JIRA status")

    p.text(M, H - 40, "Regulatory reporting: JIRA status", 17, bold=True)
    p.text(W - M, H - 34, f"Two weeks to {as_of:%-d %B %Y}", 9, colour=MUTED, align="right")
    p.text(W - M, H - 46, "Sample data for practice", 8, colour=MUTED, align="right")
    move = "unchanged" if not h["change"] else f"{'up' if h['change'] > 0 else 'down'} {abs(h['change'])}"
    p.text(M, H - 58, f"{h['open']} items are open, {move} in two weeks. {risky} of the {len(view)} items booked to "
                      f"{name} are at risk with {(day - as_of).days} days to go.", 10)

    tiles(p, H - 70, [
        ("Open items", h["open"], f"{h['opened']} opened, {h['closed']} closed in 2 weeks"),
        ("Open over 60 days", h["aged"], f"{100 * h['aged'] // max(h['open'], 1)}% of open items"),
        ("Blocked", h["blocked"], "see decisions below"),
        ("Past due date", h["past_due"], "open items only"),
        ("On Compliance list", h["compliance"], "monthly priority items still open"),
        ("Records to fix", len({f.key for f in findings}), f"{len(findings)} findings from {len(checks.CHECKS)} checks"),
    ])
    half = (W - 2 * M - 34) / 2
    right = M + half + 34
    ageing_chart(p, M, H - 142, half, items, as_of)
    flow_chart(p, right, H - 142, half, items, as_of)
    p.line(M, H - 271, W - M, H - 271)
    release_table(p, M, H - 290, half, items, as_of)
    decisions(p, right, H - 290, half, items, as_of)
    p.text(M, 22, "At risk: blocked, or not yet in testing. Full lists, ageing, blockers and record checks are in status_pack.xlsx.",
           7.5, colour=MUTED)
    p.c.save()
