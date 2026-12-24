# Pre-Arrival Triage & Handoff Agent — PoC

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

> **Independent concept PoC.** Not affiliated with or endorsed by Stryker. "LIFENET" and
> "LIFEPAK" refer only to
> the publicly described product concept — no proprietary Stryker data, code, or APIs are
> used anywhere in this project.

Demonstrates a rules-based triage agent consuming a simulated prehospital vitals/ECG
stream, drafting a structured STEMI / Stroke-suspect / Routine alert, and pushing it to a
mock ED dashboard with a human-in-the-loop accept/edit/reject workflow — end to end, in
under 5 seconds of simulated transport time.

## Data & methodology — read this before demoing

This PoC deliberately does **not** use real patient data or a trained ML model. Both
choices were made explicitly (not as a shortcut) because the real versions require
external dependencies unavailable in a single build session:

- **ECG**: a parametric, synthetic Lead II waveform (sum-of-Gaussians P-QRS-T model, see
  [`backend/app/ecg_generator.py`](backend/app/ecg_generator.py)) — not derived from
  MIMIC-IV-ECG or any real recording. Only Lead II is physiologically modeled; the "12-lead"
  view in the Ambulance screen is a cosmetic client-side derivation of that single signal
  (see the comment block in
  [`frontend/src/components/ECGTrace.tsx`](frontend/src/components/ECGTrace.tsx)).
- **Classifier**: an explainable rules/feature-threshold engine (see
  [`backend/app/triage_engine.py`](backend/app/triage_engine.py)), not a trained model.
  Training a real classifier requires MIMIC-IV diagnosis labels, which need a signed
  PhysioNet Data Use Agreement (days-long approval) — out of scope for this build.
- **Vitals**: per-scenario mean-reverting (Ornstein-Uhlenbeck) processes tuned for clinical
  plausibility, not fit to the original spec's NEMSIS/CARES reference datasets (neither is
  used in this build).
- **Stroke suspicion never comes from the ECG.** The Stroke scenario keeps the waveform
  normal and drives the alert from a simulated Cincinnati-style stroke scale instead — the
  drafted alert's own `explain.ecg_flags` says so explicitly.

**This is a capability/workflow demo, not a diagnostic device.** It is not clinically
validated, is not intended for real triage decisions, and a real MVP would need a clinical
validation path plus regulatory scoping (LIFEPAK is a real regulated device). See
`docs` note above and the in-app footer disclaimer on every screen.

## Architecture

One FastAPI backend (logical modules, not physical microservices) + one React/Vite
frontend, orchestrated by Docker Compose. SQLite instead of Postgres, and FastAPI's
in-process WebSocket broadcast instead of Redis pub/sub — both are intentional PoC
simplifications (this runs one demo at a time in one process; a real multi-instance MVP
would reintroduce Postgres for durable concurrent writes and Redis/NATS for cross-instance
fan-out).

```
Run Simulator (ecg_generator.py + vitals_generator.py)
        -> Triage Rules Engine (triage_engine.py)
        -> Alert Service (alert_service.py, SQLite)
        -> WebSocket fan-out (connection_manager.py)
        -> ED Dashboard (React)
```

## Running it

```
docker compose up --build
```

Backend containers run as uid 10001. A data volume created before that change is owned by root and
has to be handed over once: `docker compose run --rm --no-deps --user root backend chown -R app <data dir>`
(the data dir is the `volumes:` target in `docker-compose.yml`).

- Backend: http://localhost:8010 (host port 8000 was already taken by another local Docker
  project on this machine, so this PoC publishes on 8010 instead; the container still
  listens on 8000 internally)
- Frontend (dev mode, hot reload): http://localhost:5173 (`docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`)
- Frontend (demo/prod build): `docker compose up --build` → http://localhost:3000

Open the Ambulance View, pick a scenario, hit start, then open the ED Dashboard in another
tab to watch the alert arrive and review it.

## API

```
POST   /v1/runs/start                 { "scenario": "STEMI" | "Stroke" | "Neither" }
GET    /v1/runs/{run_id}
WS     /v1/runs/{run_id}/stream
GET    /v1/alerts/{run_id}
POST   /v1/alerts/{alert_id}/review   { "action": "accept" | "edit" | "reject", "notes": "..." }
WS     /v1/dashboard/stream
GET    /v1/health
```

## Tests

```
docker compose exec -e DB_PATH=/app/data/test.db backend pytest -q
```

(The `-e DB_PATH=...` override keeps test runs out of the live demo database.)

## Known PoC limitations

- Run state (live vitals/ECG streaming) lives in backend process memory only — a backend
  restart loses in-flight runs, though already-drafted alerts persist in SQLite.
- `backend/app/fixtures/ed_roster.json` is a static fixture for narrative framing, not wired
  to any real hospital bed-management/EHR system.
- No real LIFEPAK integration, no HL7/FHIR handoff to an EHR, no multi-tenant security —
  all out of scope for this PoC (requirements: [docs/TZ.md](docs/TZ.md)).
