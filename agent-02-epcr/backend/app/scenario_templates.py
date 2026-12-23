"""Scenario transcript template library.

Radio "transcripts" here are templated text generation, not audio and not a
working speech-to-text system -- presented honestly as such. Phrasing is
deliberately rigid per template because `transcript_parser.py`'s regexes are
tuned against these exact patterns. A companion `ground_truth` dict is
produced alongside each render, but it exists only to unit-test the parser's
extraction accuracy against known-correct answers -- the PCR drafting engine
never sees it, only the parser's own (re-derived) output.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from app.patient_fixtures import PatientFixture

SCENARIO_TEMPLATE_IDS = ["chest_pain", "mvc_trauma", "fall", "respiratory_distress", "stroke"]

_UNIT_IDS_BY_TEMPLATE = {
    "chest_pain": "Unit 12",
    "mvc_trauma": "Medic 8",
    "fall": "Unit 17",
    "respiratory_distress": "Rescue 23",
    "stroke": "Unit 12",
}


@dataclass
class CallMetadata:
    unit_notified: datetime
    unit_en_route: datetime
    unit_arrived_scene: datetime
    unit_left_scene: datetime
    patient_arrived_destination: datetime

    def as_dict(self) -> dict[str, str]:
        """ISO-string form, for persisting alongside a call and re-passing to
        the drafting engine on a transcript resubmit without needing to parse
        datetimes back out of storage."""
        return {
            "unit_notified": self.unit_notified.isoformat(),
            "unit_en_route": self.unit_en_route.isoformat(),
            "unit_arrived_scene": self.unit_arrived_scene.isoformat(),
            "unit_left_scene": self.unit_left_scene.isoformat(),
            "patient_arrived_destination": self.patient_arrived_destination.isoformat(),
        }


@dataclass
class RenderedTranscript:
    scenario_template: str
    text: str
    unit_id: str
    priority: int
    destination: str
    destination_prenotified: bool
    prenotify_text: str
    has_medication: bool
    has_procedure: bool
    call_metadata: CallMetadata
    ground_truth: dict = field(default_factory=dict)


def _build_call_metadata(rng: random.Random, med_offset_min: int) -> tuple[CallMetadata, datetime]:
    base = datetime(2026, 7, 19, rng.randint(6, 22), rng.randint(0, 59), tzinfo=timezone.utc)
    en_route = base + timedelta(minutes=rng.randint(1, 3))
    arrived_scene = en_route + timedelta(minutes=rng.randint(4, 9))
    med_time = arrived_scene + timedelta(minutes=med_offset_min)
    left_scene = med_time + timedelta(minutes=rng.randint(5, 15))
    arrived_destination = left_scene + timedelta(minutes=rng.randint(8, 20))
    return (
        CallMetadata(
            unit_notified=base,
            unit_en_route=en_route,
            unit_arrived_scene=arrived_scene,
            unit_left_scene=left_scene,
            patient_arrived_destination=arrived_destination,
        ),
        med_time,
    )


def _prenotify(rng: random.Random, text: str) -> tuple[bool, str]:
    if rng.random() < 0.7:
        return True, f", {text}"
    return False, ""


def _render_chest_pain(fixture: PatientFixture, rng: random.Random) -> RenderedTranscript:
    onset_minutes = rng.randint(15, 40)
    radiation = rng.choice(["left arm", "jaw", "back"])
    ecg_finding = rng.choice(["ST elevation", "ST depression", "no acute ST changes"])
    metadata, med_time = _build_call_metadata(rng, med_offset_min=rng.randint(3, 10))
    med_time_str = med_time.strftime("%H:%M")
    destination = rng.choice(["Memorial ED", "County General ED"])
    prenotified, prenotify_clause = _prenotify(rng, "cath lab notified")

    chief_complaint = f"chest pain onset {onset_minutes} minutes ago, radiating to {radiation}"
    text = (
        f"Unit 12 responding to {fixture.age}-year-old {fixture.sex}, {chief_complaint}. "
        f"Administered 324mg aspirin PO at {med_time_str}. "
        f"12-lead shows {ecg_finding}. "
        f"Transporting priority 1 to {destination}{prenotify_clause}."
    )
    return RenderedTranscript(
        scenario_template="chest_pain",
        text=text,
        unit_id="Unit 12",
        priority=1,
        destination=destination,
        destination_prenotified=prenotified,
        prenotify_text="cath lab notified",
        has_medication=True,
        has_procedure=True,
        call_metadata=metadata,
        ground_truth={
            "age": fixture.age,
            "sex": fixture.sex,
            "chief_complaint": chief_complaint,
            "medications": [{"name": "aspirin", "dose": "324mg", "route": "PO", "time": med_time_str}],
            "findings": [ecg_finding],
            "priority": 1,
            "destination": destination,
            "destination_prenotified": prenotified,
        },
    )


def _render_mvc_trauma(fixture: PatientFixture, rng: random.Random) -> RenderedTranscript:
    mechanism = rng.choice(["restrained driver", "unrestrained passenger"])
    injury_desc = rng.choice(
        ["abdominal pain and left leg deformity", "chest wall pain and right wrist deformity"]
    )
    dose = rng.choice([50, 75, 100])
    e, v, m = 4, 5, 6
    gcs_total = e + v + m
    lung_sounds = rng.choice(["clear bilaterally", "diminished on the right"])
    metadata, med_time = _build_call_metadata(rng, med_offset_min=rng.randint(3, 10))
    med_time_str = med_time.strftime("%H:%M")
    prenotified, prenotify_clause = _prenotify(rng, "trauma team activated")

    chief_complaint = f"{mechanism} in high-speed MVC, chief complaint {injury_desc}"
    text = (
        f"Medic 8 responding to {fixture.age}-year-old {fixture.sex}, {chief_complaint}. "
        f"Administered {dose}mcg fentanyl IV at {med_time_str}. "
        f"GCS {gcs_total} (E{e}V{v}M{m}), lung sounds {lung_sounds}. "
        f"Transporting priority 1 to Riverside Trauma Center{prenotify_clause}."
    )
    return RenderedTranscript(
        scenario_template="mvc_trauma",
        text=text,
        unit_id="Medic 8",
        priority=1,
        destination="Riverside Trauma Center",
        destination_prenotified=prenotified,
        prenotify_text="trauma team activated",
        has_medication=True,
        has_procedure=False,
        call_metadata=metadata,
        ground_truth={
            "age": fixture.age,
            "sex": fixture.sex,
            "chief_complaint": chief_complaint,
            "medications": [{"name": "fentanyl", "dose": f"{dose}mcg", "route": "IV", "time": med_time_str}],
            "findings": [f"GCS {gcs_total} (E{e}V{v}M{m})"],
            "priority": 1,
            "destination": "Riverside Trauma Center",
            "destination_prenotified": prenotified,
        },
    )


def _render_fall(fixture: PatientFixture, rng: random.Random) -> RenderedTranscript:
    fall_type = rng.choice(["ground-level", "fall from standing"])
    injury_site = rng.choice(["hip", "wrist", "head"])
    dose = rng.choice([2, 4])
    metadata, med_time = _build_call_metadata(rng, med_offset_min=rng.randint(3, 10))
    med_time_str = med_time.strftime("%H:%M")

    chief_complaint = f"{fall_type} fall at home, chief complaint {injury_site} pain and inability to bear weight"
    text = (
        f"Unit 17 responding to {fixture.age}-year-old {fixture.sex}, {chief_complaint}. "
        f"Administered {dose}mg morphine IV at {med_time_str}. "
        f"GCS 15 (E4V5M6), skin warm and dry. "
        f"Transporting priority 2 to St. Vincent ED."
    )
    return RenderedTranscript(
        scenario_template="fall",
        text=text,
        unit_id="Unit 17",
        priority=2,
        destination="St. Vincent ED",
        destination_prenotified=False,
        prenotify_text="",
        has_medication=True,
        has_procedure=False,
        call_metadata=metadata,
        ground_truth={
            "age": fixture.age,
            "sex": fixture.sex,
            "chief_complaint": chief_complaint,
            "medications": [{"name": "morphine", "dose": f"{dose}mg", "route": "IV", "time": med_time_str}],
            "findings": ["GCS 15 (E4V5M6)"],
            "priority": 2,
            "destination": "St. Vincent ED",
            "destination_prenotified": False,
        },
    )


def _render_respiratory_distress(fixture: PatientFixture, rng: random.Random) -> RenderedTranscript:
    onset_minutes = rng.randint(15, 45)
    spo2 = rng.randint(82, 91)
    lung_sounds = rng.choice(["diffuse wheezing", "crackles at bases"])
    metadata, med_time = _build_call_metadata(rng, med_offset_min=rng.randint(3, 10))
    med_time_str = med_time.strftime("%H:%M")
    prenotified, prenotify_clause = _prenotify(rng, "respiratory team notified")

    chief_complaint = f"acute shortness of breath onset {onset_minutes} minutes ago, history of COPD"
    text = (
        f"Rescue 23 responding to {fixture.age}-year-old {fixture.sex}, {chief_complaint}. "
        f"Administered 2.5mg albuterol nebulizer at {med_time_str}. "
        f"SpO2 {spo2}% on room air, lung sounds {lung_sounds} bilaterally. "
        f"Transporting priority 1 to County General ED{prenotify_clause}."
    )
    return RenderedTranscript(
        scenario_template="respiratory_distress",
        text=text,
        unit_id="Rescue 23",
        priority=1,
        destination="County General ED",
        destination_prenotified=prenotified,
        prenotify_text="respiratory team notified",
        has_medication=True,
        has_procedure=False,
        call_metadata=metadata,
        ground_truth={
            "age": fixture.age,
            "sex": fixture.sex,
            "chief_complaint": chief_complaint,
            "medications": [{"name": "albuterol", "dose": "2.5mg", "route": "Neb", "time": med_time_str}],
            "findings": [f"SpO2 {spo2}%"],
            "priority": 1,
            "destination": "County General ED",
            "destination_prenotified": prenotified,
        },
    )


def _render_stroke(fixture: PatientFixture, rng: random.Random) -> RenderedTranscript:
    onset_minutes = rng.randint(20, 60)
    deficit_side = rng.choice(["right", "left"])
    stroke_findings = rng.sample(["facial droop", "arm drift", "slurred speech"], k=3)
    metadata, _ = _build_call_metadata(rng, med_offset_min=rng.randint(3, 10))
    prenotified, prenotify_clause = _prenotify(rng, "stroke team notified")

    chief_complaint = f"sudden {deficit_side}-sided weakness and slurred speech onset {onset_minutes} minutes ago"
    findings_text = ", ".join(stroke_findings[:-1]) + f", and {stroke_findings[-1]}"
    text = (
        f"Unit 12 responding to {fixture.age}-year-old {fixture.sex}, {chief_complaint}. "
        f"Cincinnati stroke scale positive for {findings_text}. "
        f"12-lead shows normal sinus rhythm. "
        f"Transporting priority 1 to Memorial ED{prenotify_clause}."
    )
    return RenderedTranscript(
        scenario_template="stroke",
        text=text,
        unit_id="Unit 12",
        priority=1,
        destination="Memorial ED",
        destination_prenotified=prenotified,
        prenotify_text="stroke team notified",
        has_medication=False,
        has_procedure=True,
        call_metadata=metadata,
        ground_truth={
            "age": fixture.age,
            "sex": fixture.sex,
            "chief_complaint": chief_complaint,
            "medications": [],
            "findings": stroke_findings + ["normal sinus rhythm"],
            "priority": 1,
            "destination": "Memorial ED",
            "destination_prenotified": prenotified,
        },
    )


_RENDERERS = {
    "chest_pain": _render_chest_pain,
    "mvc_trauma": _render_mvc_trauma,
    "fall": _render_fall,
    "respiratory_distress": _render_respiratory_distress,
    "stroke": _render_stroke,
}


def render_transcript(
    scenario_template: str, fixture: PatientFixture, rng: random.Random | None = None
) -> RenderedTranscript:
    if scenario_template not in _RENDERERS:
        raise ValueError(f"Unknown scenario_template: {scenario_template!r}")
    return _RENDERERS[scenario_template](fixture, rng or random.Random())
