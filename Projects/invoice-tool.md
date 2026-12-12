# invoice-tool

Tags: #project

A small web app that lets freelancers send invoices and see who paid.

- Stack: Python, FastAPI, SQLite, plain HTML. verified: 2026-12-08 via repo
- Runs on the shared VPS, see [[hosting]]. verified: 2026-12-02 via deploy log
- Invoices are numbered per year: `2026-001`. verified: 2026-12-08 via `invoices.py`
- Open work: PDF export, see `Sessions/invoice-tool/recap.md`.

Decisions: [[2026-11-03-sqlite-first]], [[2026-12-01-weekly-invoices]].
