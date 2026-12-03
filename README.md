# Regulatory Reporting JIRA Tracker

A sample JIRA backlog of 120 regulatory reporting changes (UK and EU EMIR, MiFIR, SFTR, CFTC, CSA), with the checks, filters and two-weekly status pack needed to keep it moving.

Reporting teams find errors faster than technology can fix them. Someone has to keep the list honest: every item with the right risk category, an owner, a date and a release, and the late or risky ones raised early. This project is that job in miniature.

**All items are invented for practice.** The rule names are real. Nothing here comes from any firm.

![Status pack](docs/status_pack.png)

## What it does

1. **Builds the backlog.** `data/jira_import.csv` loads into JIRA with created dates, due dates, releases, labels and custom fields for risk category, owner and blocker. 21 errors are planted on purpose.
2. **Checks every open record** against seven rules (below) and says what is wrong.
3. **Builds the status pack** from a JIRA export: one page for the call, and a workbook with every list behind it.

| Check | Rule |
|---|---|
| R1 | Risk category is set |
| R2 | Risk category fits the problem described |
| R3 | Owner is named |
| R4 | High and Highest items have a due date |
| R5 | Description gives the issue, the impact and the acceptance test |
| R6 | Items on the Compliance priority list are booked to a release |
| R7 | Reporting errors (missing, wrong or late reports) are not rated Low |

The checks only flag. A person decides.

## When an item is escalated

- It is blocked for more than 14 days, or blocked at all while booked to the next release.
- It is booked to the next release and has not reached testing.
- It is on the Compliance list and past its due date.
- It is Highest priority and open more than 60 days. A High item that old is escalated only if something else is wrong too.

The list is ordered by priority, then reporting errors first, so a missing trade always comes before a tidy-up.

## Run it

Python 3.9 or later.

```bash
python3 -m pip install -r requirements.txt
python3 -m tracker sample                                        # writes data/jira_import.csv
python3 -m tracker check data/jira_import.csv                    # lists records to fix
python3 -m tracker pack data/jira_import.csv --as-of 2026-12-04  # writes out/status_pack.pdf and .xlsx
python3 -m pytest -q
```

To use it with JIRA itself, follow [docs/jira-setup.md](docs/jira-setup.md). The filters are in [docs/jql-filters.md](docs/jql-filters.md) and the agenda for the call is in [docs/call-agenda.md](docs/call-agenda.md).

## Tests

46 tests. The main ones: a clean backlog raises nothing, every planted error is caught by its own check and no other (ten random backlogs each), age bands and escalation limits are right to the day, and the movement in open items adds up.

## Limits

- The category check matches words in the summary. It is easy to explain and easy to fool.
- Age is counted from the day the item was raised, not the day the problem began.
- The 14 and 60 day limits are my choice. A real team would set them with Compliance.

Ansh Chordiya, [github.com/anshchordiya2002](https://github.com/anshchordiya2002)
