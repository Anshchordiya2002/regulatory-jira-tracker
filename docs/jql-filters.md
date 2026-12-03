# JQL filters

Save each one as a filter. JIRA Cloud now says `space`; older and on-premise JIRA says `project`.

| Filter | JQL |
|---|---|
| Open, most serious first | `space = RRC AND statusCategory != Done ORDER BY priority DESC, created ASC` |
| Open over 60 days | `space = RRC AND statusCategory != Done AND created <= -60d ORDER BY created ASC` |
| Blocked | `space = RRC AND statusCategory != Done AND labels = blocked ORDER BY "Blocked since" ASC` |
| Past due | `space = RRC AND statusCategory != Done AND due < startOfDay() ORDER BY due ASC` |
| Next release, not ready | `space = RRC AND fixVersion = "REG 2026.12" AND status NOT IN ("Ready for Release", Done) ORDER BY priority DESC` |
| Compliance list | `space = RRC AND statusCategory != Done AND labels = compliance-priority ORDER BY due ASC` |
| No update in 14 days | `space = RRC AND statusCategory != Done AND updated <= -14d ORDER BY updated ASC` |

## Record checks as filters

| Check | JQL (add to `space = RRC AND statusCategory != Done`) |
|---|---|
| R1 no risk category | `AND "Risk category" IS EMPTY` |
| R3 no owner | `AND Owner IS EMPTY` |
| R4 High or Highest with no due date | `AND priority IN (Highest, High) AND due IS EMPTY` |
| R6 Compliance item with no release | `AND labels = compliance-priority AND fixVersion IS EMPTY` |
| R7 reporting error rated Low | `AND "Risk category" IN (Completeness, Accuracy, Timeliness) AND priority = Low` |

R2 and R5 need the Python check, because JQL cannot judge whether words fit a category.

## Dashboard

- **Two Dimensional Filter Statistics**: status by priority, on the first filter
- **Created vs Resolved**: last 180 days, by month
- **Filter Results**: one each for Next release, Blocked and Compliance list
- **Average Age**: last 180 days
