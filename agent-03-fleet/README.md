# Fleet Readiness Agent — PoC

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

> **Independent concept PoC.** Not affiliated with or endorsed by Stryker, NASA, or UCI. No
> proprietary Stryker/LIFENET/LIFEPAK data, code, or APIs are used anywhere in this project.

Demonstrates an agent that watches a fleet of simulated devices' telemetry (battery health,
self-test results, firmware versions), predicts which units are at risk of failing using models
trained/calibrated on real data, and auto-generates service tickets with a clear reason —
visualized on a fleet-manager dashboard.

This is the third PoC in the same concept series as [Agent 01](../README.md) (Pre-Arrival Triage
& Handoff) and [Agent 02](../agent-02-epcr/README.md) (Autonomous ePCR Documentation), and runs
fully independently, on its own ports, in its own Docker Compose stack.

## Data & methodology — read this before demoing

Unlike Agents 01/02 (where the real datasets were blocked by genuine friction — PhysioNet
credentialing, NEMSIS XSD, the Synthea tool, spaCy models), this PoC's two real datasets were
small and low-friction enough to actually download and use:

- **Battery degradation**: real capacity-fade curves for 4 Li-ion cells (B0005, B0006, B0007,
  B0018) from the **NASA PCoE Li-ion Battery Aging Dataset** (Saha & Goebel, 2007 — the original
  NASA Prognostics Data Repository experiment, now hosted at
  `phm-datasets.s3.amazonaws.com/NASA/`). See
  [`backend/app/data/nasa_pcoe_capacity_fade.csv`](backend/app/data/nasa_pcoe_capacity_fade.csv)
  and [`scripts/fetch_and_curate_datasets.py`](scripts/fetch_and_curate_datasets.py) for exact
  provenance. **These are 18650-class lab cells cycled in a NASA test rig — not LIFEPAK's actual
  battery chemistry or pack design.** The degradation *shape* (capacity fading over
  charge/discharge cycles) is a legitimate real-world physics analog; the absolute
  days-to-failure numbers this PoC reports are illustrative, calibrated to these lab cells, not
  to real defibrillator batteries.
- **Self-test / mechanical risk**: a `scikit-learn` `GradientBoostingClassifier` trained on the
  real **UCI AI4I 2020 Predictive Maintenance Dataset** (archive.ics.uci.edu, dataset 601, CC BY
  4.0 — 10,000 rows, 339 real positive failures). See
  [`backend/app/data/ai4i_2020.csv`](backend/app/data/ai4i_2020.csv). **AI4I's features are
  literally industrial milling-machine sensor readings (air/process temperature, rotational
  speed, torque, tool wear), not defibrillator telemetry** — there is no public dataset of real
  EMS device self-test failures. This is an honest structural analog (the same
  feature-to-failure-label relationship shape), reframed with generic subsystem-sensor names in
  the API (`wear_pattern_flag`, `thermal_flag`, etc.) — not a claim that these are literal
  LIFEPAK self-test readings. AI4I 2020 is itself a synthetic-but-realistic dataset built to
  reflect real industrial patterns — one level removed from "real," useful for failure-mode
  diversity, not medical-device ground truth.
- **Everything else is simulated**: the fleet of 30 devices, firmware compliance states, and
  service-ticket routing (depot/technician assignment) are all mocked — out of scope for a
  UI/workflow PoC.

**This is a capability/workflow demo, not a calibrated reliability model.** It proves the
fleet-monitoring and predictive-ticketing workflow is genuinely operable with real degradation
physics behind it — it does not prove actual failure-rate accuracy for real LIFEPAK devices,
which would require real device telemetry under a data-sharing agreement.

## Architecture

```
[Fleet Telemetry Simulator] 30 mock devices, each assigned a real NASA battery trajectory +
  a real AI4I sensor-profile reference + a firmware compliance state
        -> [Battery RUL Model] rolling-window linear fit on real capacity-fade curves
        -> [Self-Test Classifier] GradientBoostingClassifier trained on real AI4I 2020
        -> [Risk Scoring] combines both + firmware into one status (green/amber/red)
        -> [Ticketing Service] auto-creates a service ticket when a threshold is crossed (deduped)
        -> [Fleet Dashboard UI] (React) Fleet Grid / Device Detail (recharts) / Service Queue
```

One FastAPI backend (SQLite, no Redis/Postgres) + one React/Vite frontend, in this directory's
own `docker-compose.yml`. Pure REST, operator-driven ticks (no WebSocket) — same pattern as
Agent 02.

## Running it

```
docker compose up --build
```

Backend containers run as uid 10001. A data volume created before that change is owned by root and
has to be handed over once: `docker compose run --rm --no-deps --user root backend chown -R app <data dir>`
(the data dir is the `volumes:` target in `docker-compose.yml`).

- Backend: http://localhost:8031
- Frontend (dev mode, hot reload): http://localhost:5175 (`docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`)
- Frontend (demo/prod build): `docker compose up --build` → http://localhost:3002

Click "Advance Fleet Tick" on the Fleet Grid a number of times to watch battery cycles/capacity
advance along the real curated curves and self-test results vary — a handful of devices will
naturally end up flagged amber/red with auto-generated tickets in the Service Queue.

## API

```
GET  /v1/health
GET  /v1/fleet                     -> device list + status/risk/days-to-threshold/firmware
GET  /v1/fleet/{device_id}         -> battery history, self-test history, firmware, projected trend
GET  /v1/tickets                   -> open + acknowledged tickets (optional ?status= filter)
POST /v1/tickets/{ticket_id}/ack   -> idempotent
POST /v1/simulator/tick            -> advances every device by one tick
```

## Tests

```
docker compose exec -e DB_PATH=/app/db_data/test.db backend pytest -q
```

## Regenerating the dataset fixtures

The two committed CSVs in `backend/app/data/` were produced once via
[`scripts/fetch_and_curate_datasets.py`](scripts/fetch_and_curate_datasets.py), run in a
throwaway container (not part of the running app). See that script's docstring for the exact
commands. Re-running it re-downloads both datasets from their original sources and overwrites
the fixtures — not needed for normal use.

## Known PoC limitations

- Only 4 of the NASA PCoE dataset's 34 batteries are used; devices are randomly assigned one of
  these 4 trajectories, not a unique curve per device.
- The cycles-to-days conversion assumes 1 cycle ≈ 1 day of operational usage — an explicit,
  simplifying PoC assumption, not derived from real LIFEPAK duty-cycle data.
- No real LIFEPAK hardware/firmware integration, no real depot/parts-inventory system
  integration, no warranty/service-contract logic — all explicitly out of scope per the original
  spec.
