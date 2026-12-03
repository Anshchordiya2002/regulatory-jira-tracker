import csv
from datetime import date

import fitz
import pytest
from openpyxl import load_workbook

from tracker import jira_csv, pack_pdf, pack_xlsx
from tracker.sample import AS_OF, sample_backlog


def test_round_trip_keeps_every_field(tmp_path):
    items, _ = sample_backlog()
    jira_csv.write(items, tmp_path / "b.csv")
    assert jira_csv.read(tmp_path / "b.csv") == items


def test_reads_jira_export_column_names_and_dates(tmp_path):
    path = tmp_path / "export.csv"
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([
            ["Summary", "Issue key", "Issue Type", "Status", "Priority", "Created", "Updated", "Due date", "Fix versions",
             "Labels", "Labels", "Custom field (Risk category)", "Custom field (Owner)", "Description"],
            ["UK EMIR: wrong notional currency on repos", "RRC-9", "Bug", "In Testing", "High", "04/Dec/26 9:15 AM",
             "04/Dec/26 9:20 AM", "12/Dec/26 12:00 AM", "REG 2026.12", "blocked", "compliance-priority", "Accuracy",
             "Reporting Tech", "Issue: x"]])
    item = jira_csv.read(path)[0]
    assert (item.key, item.created, item.due) == ("RRC-9", date(2026, 12, 4), date(2026, 12, 12))
    assert (item.risk_category, item.owner, item.labels) == ("Accuracy", "Reporting Tech", ["blocked", "compliance-priority"])


def test_missing_column_is_named(tmp_path):
    (tmp_path / "bad.csv").write_text("Summary,Status\nx,To Do\n")
    with pytest.raises(ValueError, match="priority, created"):
        jira_csv.read(tmp_path / "bad.csv")


def test_pack_is_one_page_and_the_workbook_holds_every_open_item(tmp_path):
    items, _ = sample_backlog()
    pack_pdf.build(items, tmp_path / "p.pdf", AS_OF)
    pack_xlsx.build(items, tmp_path / "p.xlsx", AS_OF)
    assert len(fitz.open(tmp_path / "p.pdf")) == 1
    wb = load_workbook(tmp_path / "p.xlsx")
    assert wb["All open items"].max_row - 4 == sum(i.is_open for i in items)
    assert wb["Record checks"].max_row - 4 == 21
