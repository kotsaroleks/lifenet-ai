# Hospital Capacity & Routing Agent — PoC

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

> **Independent concept PoC.** Not affiliated with or endorsed by Stryker, CMS, CDPHE, or
> OpenStreetMap. No proprietary Stryker/LIFENET data, code, or APIs are used anywhere in this
> project.

Demonstrates an agent that matches an incoming patient's acuity to real-time bed/specialist
availability across a real hospital network and recommends the best-fit receiving facility — not
just the nearest one — with real road-network drive times, on a map, with explainable reasoning.

This is the fifth PoC in the same concept series as [Agent 01](../README.md) (Pre-Arrival Triage
& Handoff), [Agent 02](../agent-02-epcr/README.md) (Autonomous ePCR Documentation),
[Agent 03](../agent-03-fleet/README.md) (Fleet Readiness), and
[Agent 04](../agent-04-clinical-qa/README.md) (Clinical Quality & Compliance), and runs fully
independently, on its own ports, in its own Docker Compose stack.

## Data & methodology — read this before demoing

Unlike Agents 01/02/04 (where real datasets were blocked by genuine friction), most of this PoC's
network data is genuinely real:

- **Hospital names, addresses, ownership, and CMS overall rating are real** — fetched once from
  the public **CMS Hospital General Information** dataset (`data.cms.gov`, dataset `xubh-q36u`),
  filtered to ~21 real hospitals in the Denver-Boulder, CO metro area. See
  [`scripts/fetch_and_curate_datasets.py`](scripts/fetch_and_curate_datasets.py) and the committed
  fixture at
  [`backend/app/data/hospitals_denver_metro.json`](backend/app/data/hospitals_denver_metro.json).
- **`has_emergency_department` is real CMS data** (the "Emergency Services" column) — e.g. the
  Colorado Mental Health Hospital in Fort Logan is correctly excluded from all routing candidacy
  because CMS reports it has no ED, not because of an invented rule.
- **Geolocation is real** — each hospital's address was geocoded once via **Nominatim**
  (OpenStreetMap's free geocoder), respecting its usage policy (≤1 req/sec, descriptive
  User-Agent, results cached — never geocoded live).
- **Drive times are real road-network routing** — computed at request time via **OSRM's free
  public demo server** (`router.project-osrm.org`), not a self-hosted OSRM instance with a
  regional OSM extract. That server's usage policy (≤1 req/sec, non-commercial, no uptime
  guarantee) is respected by throttling sequential calls; if it's ever slow or unreachable, the
  app falls back to a documented haversine-distance × speed-factor estimate and clearly labels
  the estimate as such in the UI (`"estimated (OSRM unavailable)"`) — it never silently pretends
  an estimate is a real route.
- **Stroke-center-level / trauma-level / cath-lab designations are hand-curated**, exactly as the
  original spec itself calls for ("a real MVP would need a maintained, agency-verified capability
  registry"). A handful of flagship designations (Denver Health, UCHealth University of Colorado
  Hospital, Swedish Medical Center, Centura St. Anthony — all real Level I trauma / Comprehensive
  Stroke Centers) are high-confidence, publicly well-documented facts; the rest are conservative,
  lower-confidence estimates or an explicit "no designation" default — never an invented claim.
  See the `CAPABILITY_OVERRIDES` comment in the curation script for exactly which is which.
- **The "live" ED capacity feed is fully synthetic** — a stylized diurnal + day-of-week occupancy
  pattern (60–95% band), *not* calibrated against the real (but frozen, COVID-era)
  HealthData.gov hospital-capacity dataset. Advanced via the "Advance Capacity Tick" control.

**This is a capability/workflow demo, not a clinical or EMTALA-compliance decision tool.** It
proves the capability-and-capacity-weighted routing logic produces genuinely better, explainable
recommendations than "nearest hospital," using real facility, geographic, and road-network data —
it does not prove real-time bed-availability access, which no public feed exposes and would
require a regional health-information-exchange partnership in a real deployment.

## Architecture

```
[Real CMS hospital data + one-time Nominatim geocoding] -> committed fixture (21 Denver-metro hospitals)
      -> [Capability Matcher] pure lookup: stroke/STEMI/trauma capability vs. hospital's real tags
      -> [OSRM Client] real drive time via public demo server, throttled, haversine fallback
      -> [Scoring Engine] weighted score (drive time + capability + capacity) -> ranked candidates + explain
      -> [Capacity Simulator] synthetic diurnal occupancy, advanced via demo tick control
      -> [Network Map UI] (React + Leaflet) pins colored by occupancy, route polylines, explain panel
```

One FastAPI backend (SQLite, no Postgres/PostGIS) + one React/Vite frontend, in this directory's
own `docker-compose.yml`. Pure REST, no WebSocket.

## Running it

```
docker compose up --build
```

Backend containers run as uid 10001. A data volume created before that change is owned by root and
has to be handed over once: `docker compose run --rm --no-deps --user root backend chown -R app <data dir>`
(the data dir is the `volumes:` target in `docker-compose.yml`).

- Backend: http://localhost:8051
- Frontend (dev mode, hot reload): http://localhost:5177 (`docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`)
- Frontend (demo/prod build): `docker compose up --build` → http://localhost:3004

> **Always pass `--build` when switching between dev and prod compose invocations.** Reusing an
> un-rebuilt image tag serves a stale build stage and the container will exit immediately.

Pick a scenario (stroke/STEMI/trauma) and a starting location, then "Get Routing Recommendation."
Watch the map draw routes to the top candidates with the recommended one highlighted, and read
the explain panel for why it beat the nearest option. Click a hospital pin for its synthetic
capacity trend chart, and click "Advance Capacity Tick" to watch pins shift color over time.

## API

```
GET  /v1/health
GET  /v1/network/hospitals                          -> real hospital list + current simulated capacity
GET  /v1/network/hospitals/{facility_id}/capacity-history
POST /v1/routing/recommend   { location: {lat, lon}, suspected_condition } -> ranked candidates + explain
POST /v1/simulator/tick                              -> advances every hospital's capacity one tick
```

## Tests

```
docker compose exec backend pytest -q
```

47 tests across geo math, the OSRM client (fully mocked, zero real network dependency), the
capability matcher, the capacity simulator, the scoring engine (including a literal reproduction
of the original spec's own example sentence as a regression check), hospital-network seeding, and
a full API smoke suite (which does exercise the real OSRM public server and real seeded data).

## Regenerating the hospital fixture

The committed fixture was produced once via
[`scripts/fetch_and_curate_datasets.py`](scripts/fetch_and_curate_datasets.py), run in a
throwaway container (see the script's own docstring for the exact command). Re-running it
re-fetches CMS data and re-geocodes every address — not needed for normal use, and please respect
Nominatim's rate-limit policy if you do.

## Known PoC limitations

- OSRM's public demo server has no uptime guarantee; if it's degraded, more candidates will show
  the haversine-fallback estimate. This is handled gracefully and labeled honestly in the UI, but
  it means demo drive times aren't always the "real" ones on a bad day.
- Capability designations for community hospitals beyond the well-documented flagship centers are
  lower-confidence, hand-curated estimates, not independently re-verified per facility.
- The synthetic capacity simulator's diurnal shape is a stylized approximation, not calibrated
  against real historical occupancy data.
- No real EMS dispatch, EHR/ADT bed-feed, or diversion-status integration — all explicitly out of
  scope for a UI/workflow PoC, per the original spec's own stated limitations.
- Docker Desktop on Windows doesn't always propagate bind-mount file-change events to the
  frontend container's native file watcher; `vite.config.ts` enables polling (`usePolling: true`)
  to work around this so dev-mode hot reload is reliable.
