# Use SQLite first

Tags: #decision
Date: 2026-11-03

**Decision:** [[invoice-tool]] starts on SQLite, not Postgres.

**Why:** one user per account, under 10k rows each, and a file is easy to back up.

**Revisit when:** two writers need the same account at once.
