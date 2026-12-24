# LifeNet AI — Backlog

Open topics for the PoC series (Agents 01–08). Status as of 2026-12-23.

## Demo & infrastructure
- [ ] **Stable public demo URL** — only if external demos are needed again. Requires an own domain + named Cloudflare Tunnel (Quick Tunnel `trycloudflare.com` hostnames cannot be reserved). The previous `demo-proxy/` (Caddy + quick tunnel) was removed in commit `fbf755b`; it can be restored from git history.
- [x] Remove the stale tunnel comment in `landing/public/index.html` (~line 244).
- [x] Vite `base: "/agent-0N/"` and `BrowserRouter basename` were added for the proxy setup; decide whether to keep them or revert now that the proxy is gone. Decided: keep (V-0.1.0).
- [x] Delete the empty leftover folder `Documents\LifeNet AI` (locked by an earlier session). Moved to Recycle Bin 2026-12-24.

## Agent 08 — Security
- [x] Improve classifier recall (currently 60.3% on NSL-KDD held-out, precision 96.7%, F1 74.3%). V-0.1.0: recall 80.6%, precision 96.2% on half of KDDTest+.
- [x] Tune detection thresholds (15 s window, 0.15 rate, cooldown 20 s) against a larger attack mix. V-0.1.0: 10 s window, 0.2 rate; cooldown unchanged (not exercised).

## Quality & delivery
- ~~Add CI (GitHub Actions) running the 8 backend test suites (400 tests total) and frontend builds.~~ (won't do)
- [x] Review "Known Limitations" sections in `LifeNet_PoC_Documentation.docx` and turn each into an issue. Decided 2026-12-24: publish only the 6 fixable ones (GitHub issues 1–6); the other 23 stay in the documentation only.
- [x] Re-capture screenshots / refresh the decks and docs if the UI changes. 2026-12-24: two Agent 08 rows in `docs/TZ.md` updated; no screenshots or decks in the repository.

## Housekeeping
- [x] The dev override is now `docker-compose.dev.yml`, so a plain `docker compose up` runs prod mode.
- [x] Agent 01 compose project name changed to `lifenetai`; remove old stopped `agent-01-poc-*` containers. Removed 2026-12-24 (images kept).
