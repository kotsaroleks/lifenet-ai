# LifeNet AI — Concept PoC Landing Page

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

A single static page (nginx serving `public/index.html`) indexing all 8 concept PoCs in this
series, with live links to the ones that are built and running.

```
docker compose up -d
```

Open http://localhost:8090.

Update `public/index.html` directly (no build step) as more PoCs come online, and redeploy with
`docker compose up -d` again (nginx picks up the file on next request — no restart needed since
it's a read-only bind mount, but a fresh container guarantees a clean cache).
