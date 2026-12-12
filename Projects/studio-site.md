# studio-site

Tags: #project

Dana's own portfolio site. Static, built with a small script, hosted on the same VPS.

- Build: `make site`, output in `dist/`. verified: 2026-11-18 via Makefile
- Contact form posts to a mail relay; the API key is in the password manager under "studio-mail". Never in the repo.
- Cloudflare-style CDNs may cache CSS for hours: bump `?v=` when styles change. verified: 2026-11-18 via response headers
