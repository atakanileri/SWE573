# Final milestone deliverables

Index for the SWE573 (Boğaziçi) final submission. The application code is frozen for this pass. This folder only points at what is being handed in.

Test credentials: see Moodle submission. They are not written in this folder.

## Links

- Repository: <https://github.com/atakanileri/SWE573>
- Live site: <https://indigenous-crafts-69l9.onrender.com>
- API docs (Swagger): <https://indigenous-crafts-69l9.onrender.com/docs>
- How to build and run, including Docker and the environment variables: [README.md](../README.md)
- API examples (three curl flows): [docs/api-examples.md](../docs/api-examples.md)
- Requirements: [docs/requirements.md](../docs/requirements.md)
- User stories: [docs/userstories.md](../docs/userstories.md)
- Stakeholders: [docs/stakeholders.md](../docs/stakeholders.md)
- AI usage record: [AI_USAGE.md](../AI_USAGE.md)
- How to run the tests: [docs/test-plan.md](../docs/test-plan.md). The same commands are in the Tests section of [README.md](../README.md). The saved pytest transcript is [docs/test-results.txt](../docs/test-results.txt) (the 6 December 2026 run, 112 passed, after the counter routes were removed).
- Milestone 2 report: [reports/m2_ileri.md](../reports/m2_ileri.md)
- v0.9 tag: <https://github.com/atakanileri/SWE573/releases/tag/v0.9> (pre-release on main, cut at code freeze). The earlier tag is [milestone-2](https://github.com/atakanileri/SWE573/releases/tag/milestone-2).
- Wiki home: <https://github.com/atakanileri/SWE573/wiki> (published). The same text is [WIKI_HOME.md](WIKI_HOME.md).

## ADRs

The decision notes are in [docs/adr/](../docs/adr/).

- [ADR 001 — What the prototype is built with](../docs/adr/001-stack.md)
- [ADR 002 — SQLite for the prototype](../docs/adr/002-database.md)
- [ADR 003 — Login, and the email check I did not build](../docs/adr/003-auth.md)
- [ADR 004 — A plain page that follows the mockup](../docs/adr/004-frontend.md)
- [ADR 005 — How the API is shaped](../docs/adr/005-api.md)
- [ADR 006 — Docker](../docs/adr/006-docker.md)
- [ADR 007 — Deploy on Render, with Postgres there and SQLite at home](../docs/adr/007-deploy.md)
- [ADR 008 — Tag and category approval](../docs/adr/008-tag-approval.md)
- [ADR 009 — Reporting a post](../docs/adr/009-reports.md)
- [ADR 010 — Admin traffic numbers](../docs/adr/010-analytics.md)
- [ADR 011 — Craft photos in Postgres](../docs/adr/011-craft-images.md)
- [ADR 012 — Stories and comments](../docs/adr/012-stories-comments.md)
- [ADR 013 — Structured size, pattern, and a YouTube link](../docs/adr/013-craft-details.md)
- [ADR 014 — A real map, pin or area](../docs/adr/014-map.md)
- [ADR 015 — Multipart crafts](../docs/adr/015-multipart-crafts.md)
- [ADR 016 — Category-specific fields](../docs/adr/016-category-fields.md)
- [ADR 017 — Email verification](../docs/adr/017-email-verification.md)
- [ADR 018 — Color picker on the Colors field](../docs/adr/018-color-picker.md)

## Design docs and diagrams

- [docs/design.md](../docs/design.md) — components and the tables for this system
- [docs/diagrams/architecture.md](../docs/diagrams/architecture.md) — the page, the API, and the two databases
- [docs/diagrams/data-model.md](../docs/diagrams/data-model.md) — the tables
- [docs/mockup.png](../docs/mockup.png) — the screen the page was aiming at
- [docs/prototype-guide.md](../docs/prototype-guide.md) — folder layout and how a click reaches the database
- [docs/release-notes-0.2.0-beta.md](../docs/release-notes-0.2.0-beta.md) — notes for the earlier beta

## Still to attach

These are not in the repo yet.

- Final report (PDF), due 11 December 2026. The Moodle upload is the copy that counts. There is no PDF in the repo at the time of this index.
- Demo, 8 December 2026. The video link goes here after the demo: _(link to be added)_.
