"""Measure Rule Library.

Five performance measures codified by hand from real, publicly published
specifications -- deliberately explicit Python functions, not ML, since QA
logic needs to be auditable and explainable to a medical director, not a
black box. These are this engineer's own reading of the published
specifications below and MUST be reviewed by an actual EMS medical director
before any real use -- see the project README.

Sources (verified via web search, not assumed from memory):
  - AHA Mission: Lifeline EMS Recognition criteria (heart.org Mission: Lifeline
    EMS Measure Narratives) -- measures 1 and 2.
  - AHA Get With The Guidelines-Stroke / Mission: Lifeline Stroke prehospital
    care measures -- measures 3 and 4.
  - AHA performance goals for dispatch-assisted CPR (published in dispatch-CPR
    compliance literature) -- measure 5.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Literal

Result = Literal["PASS", "FAIL"]
Severity = Literal["review_recommended", "urgent_review"]


@dataclass
class Case:
    case_id: str
    chief_complaint: str
    impression: str
    times: dict[str, str]  # ISO 8601 strings; keys present vary by scenario
    procedures: list[str] = field(default_factory=list)
    medications: list[dict] = field(default_factory=list)


@dataclass
class MeasureResult:
    measure_id: str
    measure_name: str
    measure_source: str
    applicable: bool
    result: Result | None
    evidence: dict
    severity: Severity | None = None


def _parse(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def _elapsed_seconds(case: Case, start_key: str, end_key: str) -> float | None:
    """None when the interval cannot be measured, including when it runs backwards."""
    if start_key not in case.times or end_key not in case.times:
        return None
    seconds = (_parse(case.times[end_key]) - _parse(case.times[start_key])).total_seconds()
    return seconds if seconds >= 0 else None


def _elapsed_minutes(case: Case, start_key: str, end_key: str) -> float | None:
    seconds = _elapsed_seconds(case, start_key, end_key)
    return None if seconds is None else seconds / 60.0


# --- Measure 1: First Medical Contact -> 12-Lead ECG <= 10 min (STEMI) -------


def _m1_applies(case: Case) -> bool:
    return case.impression == "STEMI"


def _m1_score(case: Case) -> MeasureResult:
    elapsed = _elapsed_minutes(case, "patient_contact", "ecg_acquired")
    evidence = {
        "patient_contact": case.times.get("patient_contact"),
        "ecg_acquired": case.times.get("ecg_acquired"),
        "elapsed_minutes": elapsed,
    }
    if elapsed is None:
        return MeasureResult("fmc_to_ecg_10min", _M1_NAME, _M1_SOURCE, True, "FAIL", evidence, "review_recommended")
    passed = elapsed <= 10
    severity = None if passed else ("urgent_review" if elapsed > 20 else "review_recommended")
    return MeasureResult("fmc_to_ecg_10min", _M1_NAME, _M1_SOURCE, True, "PASS" if passed else "FAIL", evidence, severity)


_M1_NAME = "First Medical Contact to 12-Lead ECG ≤ 10 min"
_M1_SOURCE = "AHA Mission: Lifeline EMS"


# --- Measure 2: Aspirin administered for suspected STEMI ---------------------


def _m2_applies(case: Case) -> bool:
    return case.impression == "STEMI"


def _m2_score(case: Case) -> MeasureResult:
    given = any(med.get("name", "").lower() == "aspirin" for med in case.medications)
    evidence = {"medications": case.medications, "aspirin_administered": given}
    severity = None if given else "review_recommended"
    return MeasureResult("aspirin_stemi", _M2_NAME, _M2_SOURCE, True, "PASS" if given else "FAIL", evidence, severity)


_M2_NAME = "Aspirin Administered for Suspected STEMI"
_M2_SOURCE = "AHA Mission: Lifeline EMS"


# --- Measure 3: Stroke on-scene time <= 15 min -------------------------------


def _m3_applies(case: Case) -> bool:
    return case.impression == "Stroke"


def _m3_score(case: Case) -> MeasureResult:
    elapsed = _elapsed_minutes(case, "scene_arrival", "scene_departure")
    evidence = {
        "scene_arrival": case.times.get("scene_arrival"),
        "scene_departure": case.times.get("scene_departure"),
        "elapsed_minutes": elapsed,
    }
    if elapsed is None:
        return MeasureResult("stroke_on_scene_15min", _M3_NAME, _M3_SOURCE, True, "FAIL", evidence, "review_recommended")
    passed = elapsed <= 15
    severity = None if passed else ("urgent_review" if elapsed > 30 else "review_recommended")
    return MeasureResult(
        "stroke_on_scene_15min", _M3_NAME, _M3_SOURCE, True, "PASS" if passed else "FAIL", evidence, severity
    )


_M3_NAME = "On-Scene Time ≤ 15 min for Suspected Stroke"
_M3_SOURCE = "AHA Mission: Lifeline Stroke / GWTG-Stroke"


# --- Measure 4: Stroke prehospital notification ------------------------------


def _m4_applies(case: Case) -> bool:
    return case.impression == "Stroke"


def _m4_score(case: Case) -> MeasureResult:
    notified = case.times.get("hospital_notified")
    at_destination = case.times.get("at_destination")
    notified_in_time = bool(notified) and bool(at_destination) and _parse(notified) < _parse(at_destination)
    evidence = {"hospital_notified": notified, "at_destination": at_destination, "notified_before_arrival": notified_in_time}
    severity = None if notified_in_time else "review_recommended"
    return MeasureResult(
        "stroke_prehospital_notification", _M4_NAME, _M4_SOURCE, True,
        "PASS" if notified_in_time else "FAIL", evidence, severity,
    )


_M4_NAME = "Prehospital Notification to Receiving Hospital for Suspected Stroke"
_M4_SOURCE = "AHA Mission: Lifeline Stroke / GWTG-Stroke"


# --- Measure 5: Call to first chest compressions <= 150s (Cardiac Arrest) ----
# Documented simplification: the real CARES/AHA metric starts at 911-call
# receipt, which precedes EMS unit-notified by dispatch processing time.
# `unit_notified` is the nearest available proxy field in this PoC's case
# schema -- see README Known Limitations.


def _m5_applies(case: Case) -> bool:
    return case.impression == "Cardiac Arrest"


def _m5_score(case: Case) -> MeasureResult:
    elapsed = _elapsed_seconds(case, "unit_notified", "first_compression")
    if elapsed is None:
        evidence = {"unit_notified": case.times.get("unit_notified"), "first_compression": case.times.get("first_compression")}
        return MeasureResult(
            "arrest_call_to_compressions_150s", _M5_NAME, _M5_SOURCE, True, "FAIL", evidence, "review_recommended"
        )

    if elapsed <= 90:
        tier = "high_performance"
    elif elapsed <= 150:
        tier = "minimal_standard"
    else:
        tier = "fail"

    evidence = {
        "unit_notified": case.times.get("unit_notified"),
        "first_compression": case.times.get("first_compression"),
        "elapsed_seconds": elapsed,
        "performance_tier": tier,
    }
    passed = tier != "fail"
    severity = None if passed else ("urgent_review" if elapsed > 300 else "review_recommended")
    return MeasureResult(
        "arrest_call_to_compressions_150s", _M5_NAME, _M5_SOURCE, True, "PASS" if passed else "FAIL", evidence, severity
    )


_M5_NAME = "Call to First Chest Compressions ≤ 150s (Cardiac Arrest)"
_M5_SOURCE = "AHA Dispatch-Assisted CPR Performance Goals"


@dataclass
class MeasureDefinition:
    measure_id: str
    name: str
    source: str
    applies: Callable[[Case], bool]
    score: Callable[[Case], MeasureResult]


MEASURE_REGISTRY: list[MeasureDefinition] = [
    MeasureDefinition("fmc_to_ecg_10min", _M1_NAME, _M1_SOURCE, _m1_applies, _m1_score),
    MeasureDefinition("aspirin_stemi", _M2_NAME, _M2_SOURCE, _m2_applies, _m2_score),
    MeasureDefinition("stroke_on_scene_15min", _M3_NAME, _M3_SOURCE, _m3_applies, _m3_score),
    MeasureDefinition("stroke_prehospital_notification", _M4_NAME, _M4_SOURCE, _m4_applies, _m4_score),
    MeasureDefinition("arrest_call_to_compressions_150s", _M5_NAME, _M5_SOURCE, _m5_applies, _m5_score),
]


def not_applicable(measure: MeasureDefinition) -> MeasureResult:
    return MeasureResult(measure.measure_id, measure.name, measure.source, False, None, {})
