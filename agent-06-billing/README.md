# Billing & Revenue Cycle Agent — PoC

> **Independent concept PoC.** Not affiliated with or endorsed by Stryker, CMS, or X12. No
> proprietary Stryker/LIFENET data, code, or APIs are used anywhere in this project.

Demonstrates an agent that extracts billable procedures from a closed PCR, prices them against
real CMS ambulance fee-schedule rates, assembles a claim-ready package, and flags likely denial
risks — informed by real CARC (Claim Adjustment Reason Code) categories — before a claim is
filed.

This is the sixth PoC in the same concept series as [Agent 01](../README.md) (Pre-Arrival Triage
& Handoff), [Agent 02](../agent-02-epcr/README.md) (Autonomous ePCR Documentation),
[Agent 03](../agent-03-fleet/README.md) (Fleet Readiness), [Agent 04](../agent-04-clinical-qa/README.md)
(Clinical Quality & Compliance), and [Agent 05](../agent-05-hospital-routing/README.md)
(Hospital Capacity & Routing), and runs fully independently, on its own ports, in its own Docker
Compose stack.

## Data & methodology — read this before demoing

- **Fee-schedule pricing is real.** The 8 ground-ambulance HCPCS rates baked into
  [`backend/app/data/fee_schedule_cy2026_co_locality01.csv`](backend/app/data/fee_schedule_cy2026_co_locality01.csv)
  were transcribed verbatim from the actual public **CMS CY2026 Ambulance Fee Schedule** file
  (`cms.gov/files/zip/cy-2026-file.zip`), for Colorado's real contractor/locality pair
  (`04112`/`01`, GPCI `1.064`). This is one representative locality — a real agency bills against
  its own single local rate anyway — and ground-EMS codes only (air ambulance codes exist in the
  real file too but are out of scope, matching this series' domain). **These are real government
  rates, but illustrative pricing only**: real agencies bill a Medicare/Medicaid/commercial payer
  mix at different, often non-public, contracted rates.
- **Denial-risk rules are heuristic**, hand-curated from publicly documented common ambulance
  denial patterns and real CARC categories (**CARC 16** missing/incomplete info, **CARC 50** not
  medically necessary per documentation, **CARC 197** precert/authorization absent, **CARC 151**
  frequency/quantity not supported) — not trained on real historical denial data. See
  [`backend/app/denial_risk_engine.py`](backend/app/denial_risk_engine.py) for exactly which
  signal triggers each flag.
- **The closed-PCR input is dual-source.** Agent 06 has its own standalone synthetic NEMSIS-shaped
  generator (so it demos fully independently, like every other agent in this series) and also
  makes a best-effort real HTTP call to **Agent 02's live backend** (`GET
  /v1/calls/{call_id}/pcr-draft`) when a real, cleared call_id is supplied — mirroring Agent
  02→Agent 01's cross-agent integration pattern exactly. Whichever source produced a given claim
  is always shown in the UI. **Neither data source has a real mileage field** — Agent 02's real
  NEMSIS subset genuinely doesn't capture it — so mileage is always synthesized and labeled
  `mileage_source: "estimated"`, never presented as real documentation.
- **The "claim" is a claim-ready summary, not a real X12 837 file** — generating a valid 837 is a
  solved, well-documented problem that adds no demo value; this summary format is what a biller
  actually looks at first.

**This is a capability/workflow demo, not a real-world denial-prediction or revenue-projection
tool.** It proves the extraction → pricing → risk-flagging pipeline works end to end against real
government fee-schedule data — it does not prove real-world denial accuracy (that needs real
claims/denial history) or full claim-lifecycle automation (837 generation, clearinghouse
submission, 835 remittance reconciliation).

## Architecture

```
[Closed PCR] either a real cleared call fetched live from Agent 02 (best-effort, falls back
  gracefully), or a standalone synthetic NEMSIS-shaped generator
      -> [HCPCS Mapper] pure decision tree: eDisposition.18 + eProcedures.03 + eMedications.*
         -> transport-level HCPCS code (A0426-A0429/A0433/A0434) + synthesized mileage (A0425)
      -> [Fee Schedule] real CY2026 CMS Colorado-locality rates -> priced line items
      -> [Denial Risk Engine] rule registry, CARC 16/50/197/151 -> denial_risk_flags
      -> [Claim Review UI] (React) line items, running total, amber risk banners, Approve/Hold
```

One FastAPI backend (SQLite, no Postgres) + one React/Vite frontend, in this directory's own
`docker-compose.yml`. Pure REST, no WebSocket.

## Running it

```
docker compose up --build
```

- Backend: http://localhost:8061
- Frontend (dev mode, hot reload): http://localhost:5178
- Frontend (demo/prod build, no override file): `docker compose -f docker-compose.yml up --build` → http://localhost:3005

> **Always pass `--build` when switching between dev and prod compose invocations**, and leave the
> stack running in **prod mode** for the landing page's links to work — a stack left in dev-override
> mode has nothing listening on the prod port.

Click "Load / Extract Claim" with the call_id field blank to generate and price a synthetic
claim. If [Agent 02](../agent-02-epcr/) is running and has a real cleared call, enter its
`call_id` to see a claim extracted from genuine live PCR data instead — the source is always
labeled in the UI.

## API

```
GET  /v1/health
POST /v1/claims/from-call/{call_id}   -> "new" (or blank) generates a synthetic claim; any other
                                          value attempts a live Agent 02 fetch first
GET  /v1/claims/{claim_id}            -> 404 if missing
POST /v1/claims/{claim_id}/review     { action: "approve"|"hold", notes } -> 404 if missing
GET  /v1/fee-schedule/{hcpcs_code}    -> 404 if unknown code
```

## Real HCPCS codes scored

| Code | Description | CY2026 CO allowed amount |
|---|---|---|
| A0425 | Ground mileage, per statute mile | $9.33/mi |
| A0426 | ALS1 non-emergency transport | $363.90 |
| A0427 | ALS1 emergency transport | $576.18 |
| A0428 | BLS non-emergency transport | $303.25 |
| A0429 | BLS emergency transport | $485.21 |
| A0432 | Paramedic ALS intercept (priced but never auto-billed — see limitations) | $530.69 |
| A0433 | ALS2 | $833.95 |
| A0434 | Specialty care transport (SCT) | $985.58 |

## Tests

```
docker compose exec backend pytest -q
```

65 tests across fee-schedule loading (asserting exact real dollar amounts), the synthetic PCR
generator, the HCPCS mapping decision tree, the dual-source PCR client (fully mocked, zero real
network dependency), the denial-risk rule registry, claim assembly/persistence, and a full API
smoke suite.

## Known PoC limitations

- **A0432 (rural paramedic intercept) is never auto-selected.** It depends on a two-unit
  dispatch/organizational fact (a volunteer BLS unit met by a separate paramedic intercept unit)
  that neither Agent 02's real NEMSIS subset nor a plausible single-call synthetic PCR can
  represent — a biller would apply this code manually.
- Mileage is always a synthesized estimate, never a real documented run-sheet figure, for either
  data source.
- Fee-schedule pricing uses one representative Colorado locality — real agencies bill their own
  specific local rate, and a real MVP would need a full locality lookup by service address.
- Denial-risk rules are heuristic, not trained on real historical claims/denial data.
- No real 837/835 claim-file generation or clearinghouse integration — out of scope per the
  original spec's own stated limitations.
