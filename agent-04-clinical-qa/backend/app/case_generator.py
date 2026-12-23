"""Synthetic NEMSIS-shaped case batch generator.

No real NEMSIS Public-Release Research Dataset records are used -- that
dataset is request-form gated with multi-day turnaround, unavailable in this
session. Cases here are generated to look like NEMSIS-shaped records (same
field names as the spec's own sample schema) but are entirely synthetic --
see the project README's Data & Methodology section.

Generation is "pass/fail-first": for each applicable measure, a PASS/FAIL
outcome is drawn first from a batch-level target pass rate, and only then
are the timestamps synthesized to be consistent with that outcome. This
avoids hoping randomly-generated timestamps happen to land in a believable
distribution, and keeps pass rates in the realistic 70-95% band real EMS
CQI reports actually show, rather than 0% or 100%.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

TEMPLATE_WEIGHTS = {
    "chest_pain_stemi": 0.25,
    "stroke": 0.25,
    "cardiac_arrest": 0.20,
    "other_noncardiac": 0.30,
}

# (low, high) band each batch's target pass rate is drawn from, per measure.
PASS_RATE_BANDS = {
    "fmc_to_ecg_10min": (0.78, 0.86),
    "aspirin_stemi": (0.90, 0.96),
    "stroke_on_scene_15min": (0.83, 0.91),
    "stroke_prehospital_notification": (0.80, 0.90),
    "arrest_call_to_compressions_150s": (0.73, 0.83),
}

SEVERE_OVERSHOOT_FRACTION = 0.175  # ~15-20% of FAILs on time-based measures are severe overshoots


@dataclass
class GeneratedCase:
    case_id: str
    chief_complaint: str
    impression: str
    times: dict[str, str]
    procedures: list[str] = field(default_factory=list)
    medications: list[dict] = field(default_factory=list)


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _draw_batch_pass_rates(rng: random.Random) -> dict[str, float]:
    return {measure_id: rng.uniform(lo, hi) for measure_id, (lo, hi) in PASS_RATE_BANDS.items()}


def _gen_chest_pain_stemi(rng: random.Random, case_id: str, pass_rates: dict[str, float]) -> GeneratedCase:
    unit_notified = datetime(2026, 7, 19, rng.randint(0, 23), rng.randint(0, 59), tzinfo=timezone.utc)
    patient_contact = unit_notified + timedelta(minutes=rng.randint(4, 9))

    m1_pass = rng.random() < pass_rates["fmc_to_ecg_10min"]
    if m1_pass:
        ecg_delta = rng.uniform(3, 10)
    else:
        severe = rng.random() < SEVERE_OVERSHOOT_FRACTION
        ecg_delta = rng.uniform(21, 35) if severe else rng.uniform(11, 20)
    ecg_acquired = patient_contact + timedelta(minutes=ecg_delta)
    at_destination = ecg_acquired + timedelta(minutes=rng.randint(10, 30))

    m2_pass = rng.random() < pass_rates["aspirin_stemi"]
    medications = [{"name": "Aspirin", "dose": "324mg", "route": "PO"}] if m2_pass else []

    return GeneratedCase(
        case_id=case_id,
        chief_complaint="Chest Pain",
        impression="STEMI",
        times={
            "unit_notified": _iso(unit_notified),
            "patient_contact": _iso(patient_contact),
            "ecg_acquired": _iso(ecg_acquired),
            "at_destination": _iso(at_destination),
        },
        procedures=["12-Lead ECG", "IV Access"],
        medications=medications,
    )


def _gen_stroke(rng: random.Random, case_id: str, pass_rates: dict[str, float]) -> GeneratedCase:
    unit_notified = datetime(2026, 7, 19, rng.randint(0, 23), rng.randint(0, 59), tzinfo=timezone.utc)
    patient_contact = unit_notified + timedelta(minutes=rng.randint(4, 9))
    scene_arrival = patient_contact + timedelta(minutes=rng.randint(1, 3))

    m3_pass = rng.random() < pass_rates["stroke_on_scene_15min"]
    if m3_pass:
        on_scene_delta = rng.uniform(8, 15)
    else:
        severe = rng.random() < SEVERE_OVERSHOOT_FRACTION
        on_scene_delta = rng.uniform(31, 45) if severe else rng.uniform(16, 30)
    scene_departure = scene_arrival + timedelta(minutes=on_scene_delta)
    at_destination = scene_departure + timedelta(minutes=rng.randint(10, 25))

    m4_pass = rng.random() < pass_rates["stroke_prehospital_notification"]
    times = {
        "unit_notified": _iso(unit_notified),
        "patient_contact": _iso(patient_contact),
        "scene_arrival": _iso(scene_arrival),
        "scene_departure": _iso(scene_departure),
        "at_destination": _iso(at_destination),
    }
    if m4_pass:
        gap_minutes = (at_destination - scene_departure).total_seconds() / 60
        notify_offset = rng.uniform(1, max(gap_minutes - 1, 1.5))
        hospital_notified = scene_departure + timedelta(minutes=notify_offset)
        times["hospital_notified"] = _iso(hospital_notified)

    return GeneratedCase(
        case_id=case_id,
        chief_complaint="Suspected Stroke",
        impression="Stroke",
        times=times,
        procedures=["Stroke Screen (Cincinnati)"],
        medications=[],
    )


def _gen_cardiac_arrest(rng: random.Random, case_id: str, pass_rates: dict[str, float]) -> GeneratedCase:
    unit_notified = datetime(2026, 7, 19, rng.randint(0, 23), rng.randint(0, 59), tzinfo=timezone.utc)

    m5_pass = rng.random() < pass_rates["arrest_call_to_compressions_150s"]
    if m5_pass:
        compression_delay_s = rng.uniform(30, 90) if rng.random() < 0.5 else rng.uniform(91, 150)
    else:
        severe = rng.random() < SEVERE_OVERSHOOT_FRACTION
        compression_delay_s = rng.uniform(301, 420) if severe else rng.uniform(151, 300)
    first_compression = unit_notified + timedelta(seconds=compression_delay_s)
    at_destination = first_compression + timedelta(minutes=rng.randint(15, 35))

    return GeneratedCase(
        case_id=case_id,
        chief_complaint="Cardiac Arrest",
        impression="Cardiac Arrest",
        times={
            "unit_notified": _iso(unit_notified),
            "first_compression": _iso(first_compression),
            "at_destination": _iso(at_destination),
        },
        procedures=["CPR", "Defibrillation/AED", "Airway Management", "IV/IO Access"],
        medications=[{"name": "Epinephrine", "dose": "1mg", "route": "IV"}],
    )


def _gen_other_noncardiac(rng: random.Random, case_id: str, pass_rates: dict[str, float]) -> GeneratedCase:
    unit_notified = datetime(2026, 7, 19, rng.randint(0, 23), rng.randint(0, 59), tzinfo=timezone.utc)
    patient_contact = unit_notified + timedelta(minutes=rng.randint(4, 9))
    at_destination = patient_contact + timedelta(minutes=rng.randint(15, 40))

    complaint, impression = rng.choice(
        [("Abdominal Pain", "Abdominal Pain"), ("Fall", "Injury, Non-Life-Threatening")]
    )

    return GeneratedCase(
        case_id=case_id,
        chief_complaint=complaint,
        impression=impression,
        times={
            "unit_notified": _iso(unit_notified),
            "patient_contact": _iso(patient_contact),
            "at_destination": _iso(at_destination),
        },
        procedures=["IV Access"],
        medications=[],
    )


_TEMPLATE_GENERATORS = {
    "chest_pain_stemi": _gen_chest_pain_stemi,
    "stroke": _gen_stroke,
    "cardiac_arrest": _gen_cardiac_arrest,
    "other_noncardiac": _gen_other_noncardiac,
}


def generate_batch(batch_size: int, seed: int | None = None) -> tuple[str, list[GeneratedCase]]:
    rng = random.Random(seed)
    # A shared random suffix ties case_ids to their batch AND keeps them
    # globally unique across repeated generate_batch() calls -- case_id is a
    # DB primary key, so per-batch-only sequential ids (e.g. "..._000000")
    # would collide the moment a second batch is generated.
    batch_suffix = uuid.uuid4().hex[:6]
    batch_id = f"batch_{datetime.now(timezone.utc).strftime('%Y%m%d')}_{batch_suffix}"
    pass_rates = _draw_batch_pass_rates(rng)

    templates = list(TEMPLATE_WEIGHTS.keys())
    weights = list(TEMPLATE_WEIGHTS.values())

    cases = []
    for i in range(batch_size):
        template = rng.choices(templates, weights=weights, k=1)[0]
        case_id = f"cq_synth_{batch_suffix}_{i:04d}"
        cases.append(_TEMPLATE_GENERATORS[template](rng, case_id, pass_rates))

    return batch_id, cases
