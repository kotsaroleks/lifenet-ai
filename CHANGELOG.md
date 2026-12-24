# Changelog

> This project is built only from publicly available information and open datasets. It uses nothing that belongs to Stryker or LIFENET: no proprietary data, code, APIs or materials.

## V-0.1.2 - 2026-12-25

### Added
- Web version of the documentation on GitHub Pages (`docs/index.html`, styles in `docs/_head.html`): https://kotsaroleks.github.io/lifenet-ai/
- A statement in the documents that the project is built only from publicly available information and open datasets and uses nothing that belongs to Stryker or LIFENET.

### Changed
- `docs/TZ.md`: Agent 08 acceptance criteria now match V-0.1.1 (precision 96.2%, recall 80.6%, detection window 10 s).
- `LifeNet_PoC_Documentation.docx`: added the sources statement and the missing style definitions, so headings survive conversion.
- Security & Anomaly Watch (agent-08): the detection comment in `config.py` describes the 10 s window and 0.2 rate. No behaviour change.
- Repository: made public. Internal working files and a scratch file are no longer tracked.

## V-0.1.1 - 2026-12-24

### Fixed
- Documentation (`LifeNet_PoC_Documentation.docx`, Agent 08 section): the detection window is now 10 s (was 15 s), and the held-out metrics now match the current model: accuracy 87.2%, precision 96.2%, recall 80.6%, F1 87.7%. The sentence states that these are measured on half B of KDDTest+ (11,272 rows) and that the threshold 0.1583 was selected on half A. Formatting of the document was not changed.

## V-0.1.0 - 2026-12-24

### Changed
- Security & Anomaly Watch (agent-08): the escalation threshold now comes from the classifier metadata (`threshold` in `anomaly_classifier_meta.json`) instead of a hard-coded `0.5`. The committed model is unchanged. The threshold is 0.1583, selected on half A of KDDTest+ with minimum precision 0.955. On half B it gives precision 0.9622 and recall 0.8063 (threshold 0.5 on the same half: precision 0.9717, recall 0.61).
- Security & Anomaly Watch (agent-08): detection window 15 s -> 10 s and anomaly rate threshold 0.15 -> 0.2, chosen by a grid over window, rate and cooldown on half A. Floor (5) and cooldown (20 s) are unchanged. On the harness background run (1 hour) false incidents stay at 0; detected share per category is not lower (dos 0.96 -> 0.98, probe 0.97 -> 0.98, r2l 0.12 -> 0.12, u2r 0.54 -> 0.65).
- Security & Anomaly Watch (agent-08): the frontend chart threshold line matches the backend threshold; README metrics updated.
- Demo script (`scripts/demo.ps1`): printed URLs for the ambulance and dashboard pages now include the `/agent-01` prefix.
- Landing page (`landing/public/index.html`): comment about the reverse proxy replaced with the direct-access behaviour.

### Added
- `agent-08-security/scripts/eval_detection.py`: deterministic offline harness that replays flows through the real detection service with virtual time.
- Tests: `test_threshold.py`, `test_normal_label.py`, `test_eval_detection.py` (the last one runs only in a mounted container, see below).
- `train_classifier.py --select-threshold`: updates threshold and metrics in the metadata without retraining.

### Fixed
- Security & Anomaly Watch (agent-08): a breach whose dominant category was `normal` raised `KeyError` in the detection service. The label `normal` is now mapped to "Anomalous Network Traffic Pattern". The telemetry loop previously caught this error per tick and dropped that tick's escalation.

### Known limitations
- The threshold and the detection window/rate were both selected on half A of KDDTest+; no independent measurement exists for the M2.2 values.
- Cooldown is not exercised: bursts in the harness are 60 s apart, longer than the 20 s cooldown.
- One harness test (AC2) does not check the attack categories of the rows.
- Comment in `backend/app/config.py` (lines 17-21) still refers to the old 15 s window and 0.15 rate.
- The demo was not run live.
