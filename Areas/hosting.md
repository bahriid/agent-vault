# Hosting

Tags: #area #infra

How Dana's small apps are deployed.

- One small VPS runs all client apps behind a reverse proxy. verified: 2026-12-02 via provider dashboard
- Deploys are a `git push` to `main`; CI builds an image and the server pulls it. verified: 2026-12-02 via CI run log
- DNS lives at the registrar; TLS certificates renew by themselves. verified: 2026-11-20 via certificate expiry check
- Backups: nightly database dump, kept 14 days. verified: 2026-10-05 via restore test
