"""Command line.

python3 -m tracker sample                    make data/jira_import.csv (load this into JIRA)
python3 -m tracker check data/export.csv     list open records that need fixing
python3 -m tracker pack  data/export.csv     build out/status_pack.pdf and out/status_pack.xlsx
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from . import checks, jira_csv, metrics
from .sample import AS_OF, sample_backlog


def main() -> None:
    ap = argparse.ArgumentParser(prog="tracker", description="Status pack for a regulatory reporting JIRA backlog")
    ap.add_argument("command", choices=["sample", "check", "pack"])
    ap.add_argument("csv", nargs="?", type=Path, default=Path("data/jira_import.csv"))
    ap.add_argument("--as-of", type=date.fromisoformat, default=None, help="report date, YYYY-MM-DD (default: today)")
    ap.add_argument("--out", type=Path, default=Path("out"))
    args = ap.parse_args()

    if args.command == "sample":
        items, planted = sample_backlog()
        jira_csv.write(items, args.csv)
        print(f"{args.csv}: {len(items)} items, {sum(i.is_open for i in items)} open, {len(planted)} errors planted "
              f"(report date {AS_OF})")
        return

    items = jira_csv.read(args.csv)
    if args.command == "check":
        findings = checks.check_all(items)
        for f in sorted(findings, key=lambda f: (f.check, f.key)):
            print(f"{f.check}  {f.key:<8} {f.detail}")
        print(f"\n{len(findings)} findings on {len({f.key for f in findings})} of {sum(i.is_open for i in items)} open items")
        return

    from . import pack_pdf, pack_xlsx          # only the pack needs reportlab and openpyxl
    as_of = args.as_of or date.today()
    pack_pdf.build(items, args.out / "status_pack.pdf", as_of)
    pack_xlsx.build(items, args.out / "status_pack.xlsx", as_of)
    h = metrics.headline(items, as_of)
    print(f"{h['open']} open, {h['aged']} over 60 days, {h['blocked']} blocked, "
          f"{len(metrics.escalations(items, as_of))} escalations. Pack written to {args.out}/")


if __name__ == "__main__":
    main()
