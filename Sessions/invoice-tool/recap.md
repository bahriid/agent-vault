# invoice-tool recap

Status: active

## Done
- 2026-12-08: invoice numbers now restart each year. verified: 2026-12-08 via `pytest`
- 2026-12-10: weekly reminder job added, see [[2026-12-01-weekly-invoices]].

## Why
Dana's pilot users asked for reminders and a PDF they can send from their own mail.

## Next
1. PDF export (WeasyPrint). Check totals on a 2-page invoice.
2. Ask Dana whether the reminder text should be editable.

## Failed
- ReportLab tables broke on long item names; switched to HTML to PDF.
