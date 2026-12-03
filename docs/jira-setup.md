# Load the backlog into JIRA

About 30 minutes. The free JIRA plan is enough.

1. Create a free JIRA Cloud site at atlassian.com.
2. Create a **company-managed** Kanban space. Name it `Regulatory Reporting Change`, key `RRC`.
3. Add two statuses to its workflow: `In Testing` and `Ready for Release`. Do this first, because the importer can use statuses but cannot create them.
4. Go to **Settings, System, External System Import, CSV**. If the new import screen opens, choose to switch to the old experience.
5. Choose `data/jira_import.csv`, pick the RRC space, and set the date format to `yyyy-MM-dd`.
6. Map the columns:

| CSV column | JIRA field |
|---|---|
| Summary, Description, Priority, Status, Labels, Due date, Fix version | the field with the same name |
| Work type | Work type |
| Created, Updated, Resolved | the matching date fields |
| Risk category | new custom field, select list |
| Owner, Blocked by, Reference | new custom field, short text |
| Blocked since | new custom field, date |

7. Map the values for Status, Priority and Work type. If your board says `Selected for Development` or `Backlog`, map `To Do` to it.
8. Import, then spot-check five items against the CSV.
9. Save the filters in [jql-filters.md](jql-filters.md) and build the dashboard.
10. To refresh the pack, open the first filter, remove the open-items condition so closed items are included, export as CSV (all fields) and run:

```bash
python3 -m tracker pack ~/Downloads/export.csv
```
