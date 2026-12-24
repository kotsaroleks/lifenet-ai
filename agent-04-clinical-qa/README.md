# Clinical Quality & Compliance Agent — PoC

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

> **Independent concept PoC.** Not affiliated with or endorsed by Stryker, the American Heart
> Association, NEMSIS, or CARES. No proprietary Stryker/LIFENET data, code, or APIs are used
> anywhere in this project.

Demonstrates an agent that scores closed EMS cases against published STEMI/stroke/cardiac-arrest
performance measures, flags deviations with concrete evidence, routes them to a physician-review
queue, and assembles a CQI (Continuous Quality Improvement) report — exportable as a PDF.

This is the fourth PoC in the same concept series as [Agent 01](../README.md) (Pre-Arrival Triage
& Handoff), [Agent 02](../agent-02-epcr/README.md) (Autonomous ePCR Documentation), and
[Agent 03](../agent-03-fleet/README.md) (Fleet Readiness), and runs fully independently, on its
own ports, in its own Docker Compose stack.

## Data & methodology — read this before demoing

- **Measure definitions are real.** The 5 scored performance measures are this engineer's own
  reading of published AHA Mission: Lifeline EMS / GWTG-Stroke recognition materials and
  dispatch-assisted-CPR performance literature — not invented thresholds. See
  [`backend/app/measure_library.py`](backend/app/measure_library.py) for the exact logic and
  each measure's cited source. **This has not been reviewed by a medical director and must not
  be treated as a certified quality-measure implementation.**
- **The case batch is synthetic.** The spec's real case-level source — the NEMSIS Public-Release
  Research Dataset — is request-form gated with multi-day turnaround, the same blocking friction
  as Agents 01/02's sources. So `POST /v1/cases/generate` produces NEMSIS-*shaped* synthetic
  cases (see [`backend/app/case_generator.py`](backend/app/case_generator.py)), deliberately
  **not** prefixed `nemsis_rds_...` like the spec's illustrative sample, to avoid implying false
  provenance. Pass/fail outcomes are drawn first from realistic target bands, then timestamps are
  built consistent with that draw.
- **The CARES benchmark figures on the CQI report are real 2024 statistics** (bystander CPR
  rate, survival to discharge, favorable neurologic survival) — see
  `CARES_BENCHMARK_CONTEXT` in
  [`backend/app/cqi_report.py`](backend/app/cqi_report.py). They are shown for context only;
  CARES/NEMSIS case definitions and this PoC's synthetic population are **not** a like-for-like
  match, and the report says so.
- **The physician-review workflow is mocked.** Review actions (Justified / Deviation Confirmed)
  persist to this PoC's own database only — there is no real medical-director sign-off, EMS
  agency integration, or audit-grade record retention.

**This is a capability/workflow demo, not a certified compliance tool.** It proves the
scoring → flagging → review → reporting loop is genuinely operable against real, sourced measure
definitions — it does not certify any real EMS agency's actual compliance.

## Architecture

```
[Case Batch] synthetic, NEMSIS-shaped (or POST /v1/cases/import for caller-supplied cases)
      -> [Measure Rule Library] 5 real AHA-sourced measures, explicit pass/fail/N-A per case
      -> [Scoring Engine] scores every applicable measure, writes one DeviationFlag per FAIL
      -> [Review Queue UI] sort/filter flags by severity, drill into evidence, Justify/Confirm
      -> [CQI Report] on-the-fly pass-rate aggregation + real CARES benchmark context
      -> [PDF Export] WeasyPrint HTML -> PDF, no headless Chrome
```

One FastAPI backend (SQLite, no Redis/Postgres) + one React/Vite frontend, in this directory's
own `docker-compose.yml`. Pure REST, no WebSocket — same pattern as Agents 02/03.

## Running it

```
docker compose up --build
```

Backend containers run as uid 10001. A data volume created before that change is owned by root and
has to be handed over once: `docker compose run --rm --no-deps --user root backend chown -R app <data dir>`
(the data dir is the `volumes:` target in `docker-compose.yml`).

- Backend: http://localhost:8041
- Frontend (dev mode, hot reload): http://localhost:5176 (`docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`)
- Frontend (demo/prod build): `docker compose up --build` → http://localhost:3003

> **Always pass `--build` when switching between dev and prod compose invocations.** Reusing an
> un-rebuilt image tag serves a stale build stage (the dev override targets an intermediate
> `deps` stage; a later prod `up -d` without `--build` will reuse that tag as-is and the
> container will exit immediately, since it inherits base `node`'s bare-REPL CMD).

Click "Load Demo Batch" on the Review Queue to generate 200 synthetic cases and see the flags
that fall out. Click into a flag to see its evidence, the case's full 5-measure scorecard
(including why the other measures are N/A), and submit a review. Visit CQI Report for pass rates
and the real CARES benchmark panel, then Export PDF.

## API

```
GET  /v1/health
POST /v1/cases/generate            { batch_size: 200 }  -> demo one-step generate+score+flag
POST /v1/cases/import              -> bulk-load caller-supplied NEMSIS-shaped case JSON
GET  /v1/cases/{case_id}/scoring   -> all 5 MeasureResult entries (incl. N/A) for one case
GET  /v1/flags?status=pending&batch_id=...
POST /v1/flags/{flag_id}/review    { status: "justified"|"deviation_confirmed", notes }
GET  /v1/reports/cqi?period=latest|all|{batch_id}&format=json|pdf
```

## Scored measures

| Measure | Applies to | Source |
|---|---|---|
| First Medical Contact → 12-Lead ECG ≤ 10 min | STEMI | AHA Mission: Lifeline EMS |
| Aspirin administered | STEMI | AHA Mission: Lifeline EMS |
| On-scene time ≤ 15 min | Stroke | AHA Mission: Lifeline / GWTG-Stroke |
| Prehospital notification to receiving hospital | Stroke | AHA Mission: Lifeline / GWTG-Stroke |
| Call → first chest compressions ≤ 150s (≤90s high-performance) | Cardiac Arrest | AHA Dispatch-Assisted CPR Performance Goals |

## Tests

```
docker compose exec -e DB_PATH=/app/db_data/test.db backend pytest -q
```

51 tests across the measure library, case generator, scoring engine, flag service, CQI report,
PDF export, and a full API smoke suite.

## Known PoC limitations

- The cardiac-arrest measure's "call" anchor is `unit_notified` (nearest available proxy in this
  case shape), not true 911-call receipt — the real CARES/AHA metric starts at call receipt,
  which precedes unit notification by dispatch-processing time. Stated explicitly in
  `measure_library.py`'s docstring for that measure.
- The CARES national benchmark figures are real but drawn from a different population/case-mix
  than this PoC's synthetic batch — see the CQI report's own caveat text.
- `POST /v1/cases/generate` batches are unseeded (genuinely random each click, by design, so
  repeated demo runs don't look identical) — individual measure pass rates will drift a few
  points around their configured target bands rather than landing exactly on them.
- No real EMS agency, NEMSIS submission, or medical-director identity/auth integration — all
  explicitly out of scope for a UI/workflow PoC.
