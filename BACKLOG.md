# LifeNet AI — Backlog

Open topics for the PoC series (Agents 01–08). Status as of 2026-12-23.

## Demo & infrastructure
- [ ] **Stable public demo URL** — only if external demos are needed again. Requires an own domain + named Cloudflare Tunnel (Quick Tunnel `trycloudflare.com` hostnames cannot be reserved). The previous `demo-proxy/` (Caddy + quick tunnel) was removed in commit `7060007`; it can be restored from git history.
- [ ] Remove the stale tunnel comment in `landing/public/index.html` (~line 244).
- [ ] Vite `base: "/agent-0N/"` and `BrowserRouter basename` were added for the proxy setup; decide whether to keep them or revert now that the proxy is gone.
- [ ] Delete the empty leftover folder `Documents\LifeNet AI` (locked by an earlier session).

## Agent 08 — Security
- [ ] Improve classifier recall (currently 60.3% on NSL-KDD held-out, precision 96.7%, F1 74.3%).
- [ ] Tune detection thresholds (15 s window, 0.15 rate, cooldown 20 s) against a larger attack mix.

## Quality & delivery
- [ ] Add CI (GitHub Actions) running the 8 backend test suites (400 tests total) and frontend builds.
- [ ] Review "Known Limitations" sections in `LifeNet_PoC_Documentation.docx` and turn each into an issue.
- [ ] Re-capture screenshots / refresh the decks and docs if the UI changes.

## Housekeeping
- [ ] Always run compose with `-f docker-compose.yml` for prod mode (the dev override breaks prod frontends); consider renaming the override to `docker-compose.dev.yml`.
- [ ] Agent 01 compose project name changed to `lifenetai`; remove old stopped `agent-01-poc-*` containers.
