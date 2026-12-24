# Security & Anomaly Watch Agent — PoC

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

> **Independent concept PoC.** Not affiliated with or endorsed by Stryker, the Canadian Institute
> for Cybersecurity (UNB), or HHS. No proprietary Stryker/LIFENET data, code, or APIs are used
> anywhere in this project.

Demonstrates an agent that continuously monitors simulated Gateway/Server data-flow telemetry,
classifies flows as benign or anomalous using a real classifier trained on labeled intrusion data,
escalates breaches into fully-audited incidents, and visualizes it all on a live SOC dashboard.

This is the eighth and final PoC in the "LifeNet AI" concept series — see [Agent 01](../README.md)
through [Agent 07](../agent-07-training/README.md) for the rest. Runs fully independently, on its
own ports, in its own Docker Compose stack.

## Data & methodology — read this before demoing

- **The anomaly classifier is a real RandomForestClassifier**, trained on the real **NSL-KDD**
  intrusion-detection benchmark (a well-documented, widely-cited improved version of the classic
  KDD Cup 99 dataset). This substitutes for the spec's originally-named **CICIDS2017**, which
  requires registering with UNB's Canadian Institute for Cybersecurity under research-use terms
  ("budget a few days for approval, not instant download" — the spec's own words) — the same
  blocking friction as several other agents' originally-named sources in this series. NSL-KDD is
  freely downloadable with zero registration. See [`scripts/train_classifier.py`](scripts/train_classifier.py).
  **Real held-out metrics against `KDDTest+`** (125,973 real training rows; measured on half B,
  11,272 rows — see [`anomaly_classifier_meta.json`](backend/app/data/anomaly_classifier_meta.json)):

  | Metric | Value |
  |---|---|
  | Accuracy | 87.17% |
  | Precision | 96.22% |
  | Recall | 80.63% |
  | F1 | 87.74% |
  | Escalation threshold | 0.1583 |

  The threshold was selected on half A with minimum precision 0.955 on A. For baseline comparison,
  threshold 0.5 on the same half B produced precision 0.9717 and recall 0.61. These are the
  *actual* numbers this exact model produced, not invented. NSL-KDD's test set intentionally
  includes attack subtypes absent from training (a known design feature testing generalization),
  while the selected threshold provides a stronger balance between precision and recall for this
  PoC.
- **The Gateway/Server topology is entirely simulated** — a small fixed set of mock hostnames
  styled after LIFENET's *publicly described* Gateway → Server architecture shape, not a
  representation of real infrastructure (which is proprietary and unknown to this PoC). Every
  flow's actual feature values (duration, byte counts, connection flags) are real NSL-KDD data,
  honestly mapped onto that fictional topology — see [`backend/app/flow_simulator.py`](backend/app/flow_simulator.py).
- **Injected demo attacks are pre-selected, not randomly occurring.** `POST
  /v1/simulator/inject-attack` streams real NSL-KDD attack rows that the trained model itself
  scores with high confidence (see `demo_attack_pool.json`, built once by the training script) —
  genuinely real data, genuinely high-confidence to this specific model, timed for the
  presentation rather than occurring at a random point. This is exactly what the original spec's
  own "What's mocked and why" section sanctions.
- **Real HHS OCR Breach Portal context** (used for narrative framing only, never for model
  training): in 2024, **725 large healthcare data breaches** were reported to HHS OCR, of which
  **hacking/IT incidents caused 81%**, affecting **241,582,022 individuals** (99.45% of all
  victims that year). These are the actual, current public statistics.
- **NSL-KDD reflects a well-validated *modeling-technique* benchmark from an older era** — not a
  current threat-intelligence feed. Attack techniques and traffic patterns have evolved
  substantially since. Say this clearly in any pitch.

**This is a capability/workflow demo, not a security assessment of any real system.** It proves
the detection-and-escalation workflow is real and fast, backed by a genuinely trained classifier
on real attack data — it proves nothing about the security of a real LIFENET deployment, which
would require the platform owner's direct involvement and real telemetry.

## Architecture

```
[Flow Simulator] real NSL-KDD rows -> fictional Gateway/Server topology
      -> [Anomaly Classifier] real RandomForest, trained once, committed artifact
      -> [Detection Service] rolling 10s window, rate+floor escalation, cooldown guard
      -> [Escalation & Audit Service] IncidentRow + full timestamped audit trail
      -> [WebSocket broadcast] flow + incident messages, live
      -> [SOC Dashboard UI] (React) flow volume, anomaly score trend, incident queue/detail
```

One FastAPI backend (SQLite, no Postgres) + one React/Vite frontend. The telemetry producer is
the first genuinely process-lifetime background task in this PoC series (every prior agent's
background work is either per-run/bounded or tick-driven by an HTTP POST).

## Running it

```
docker compose up --build
```

Backend containers run as uid 10001. A data volume created before that change is owned by root and
has to be handed over once: `docker compose run --rm --no-deps --user root backend chown -R app <data dir>`
(the data dir is the `volumes:` target in `docker-compose.yml`).

- Backend: http://localhost:8082
- Frontend (dev mode, hot reload): http://localhost:5181 (`docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build`)
- Frontend (demo/prod build): `docker compose up --build` → http://localhost:3007

> **Port note**: this agent uses 8082/3007/5181 instead of the series' otherwise-strict
> `80{N}1`/`300{N-1}`/`517{N+2}` sequence (which would be 8081/3007/5180) because 8081 and 5180 are
> occupied by unrelated pre-existing containers on this host, not part of this build series.
>
> **Always pass `--build` when switching between dev and prod compose invocations**, and leave the
> stack running in **prod mode** for the landing page's links to work.

Open the SOC Dashboard: watch the calm baseline (flow volume + anomaly score trend, mostly low),
then click one of the "Inject Demo Attack" buttons — watch the anomaly score visibly climb past
the escalation threshold, a new incident card appear with severity coloring, and its audit trail
populate live. Click the incident for full evidence, then acknowledge it.

## API

```
GET  /v1/health
WS   /v1/telemetry/stream
GET  /v1/incidents
GET  /v1/incidents/{incident_id}
POST /v1/incidents/{incident_id}/ack
POST /v1/simulator/inject-attack   { category: "dos"|"probe"|"r2l"|"u2r" }
```

(The spec's illustrative category names — `"infiltration"`/`"ddos"`/`"brute_force"`, borrowed
from CICIDS2017's naming — are renamed to NSL-KDD's real 4 categories, since that's the dataset
actually powering this classifier.)

## Regenerating the classifier

The committed artifacts (`anomaly_classifier.joblib`, `anomaly_classifier_meta.json`,
`demo_attack_pool.json`) were produced once via [`scripts/train_classifier.py`](scripts/train_classifier.py).
The running app never retrains — NSL-KDD's 126K rows with one-hot-expanded categoricals make
refitting on every container restart both slow and non-reproducible across restarts/reviewers'
machines. Re-run the script only if you want to retrain (e.g. after changing hyperparameters).

## Tests

```
docker compose exec backend pytest -q
```

Covers the classifier (artifact loading, score bounds, known-attack-rows-score-higher), the flow
simulator (real-row sampling, attack-burst logic), the Detection Service (rolling-window
escalation thresholds, the cooldown/re-escalation guard, the ack-clears-guard-immediately edge
case), the Incident/Audit Service (evidence, audit trail, idempotent ack), and a full API smoke
suite including a live WebSocket test that injects a real attack and waits for a genuine
escalated incident.

## Known PoC limitations

- CICIDS2017 was the spec's originally-named dataset; NSL-KDD is a real, legitimate but
  different intrusion-detection benchmark, substituted for access-friction reasons (see above).
- Flow records are ephemeral (never persisted) — only escalated incidents are stored durably.
- The Gateway/Server topology, hostnames, and "attack" timing are all demo constructs; no real
  LIFENET integration, no real intrusion-response actions, no compliance certification (SOC 2,
  HITRUST) claims.
- Detection thresholds (rate, floor, cooldown, window) are explicit, documented PoC judgment
  calls, not derived from any real incident-response tuning process.
