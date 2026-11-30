# Architecture diagram

This is the shape of the running system. The written version is in `docs/design.md`.

```mermaid
flowchart LR
  page["Browser page<br/>index.html, styles.css, app.js"]
  api["FastAPI process<br/>pages and /api"]
  sqldb["SQLAlchemy"]
  sqlite["SQLite file<br/>local and Docker Compose"]
  pg["Postgres<br/>Render"]

  page -->|"same origin, /api"| api
  api --> sqldb
  sqldb --> sqlite
  sqldb --> pg
```

The page and the API are one process. Locally and in Docker Compose that process talks to a SQLite file. The Render site talks to Postgres. The models are the same either way (`docs/adr/002-database.md`, `docs/adr/007-deploy.md`).
