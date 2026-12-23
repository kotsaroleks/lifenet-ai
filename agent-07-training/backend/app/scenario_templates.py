"""Hand-authored branching scenario templates, referenced to the real NHTSA
National EMS Education Standards (see protocol_library.py). This is
inherently a content-authoring task, not something pulled from a dataset --
per the spec's own "What's mocked and why" section. Quality depends entirely
on the care taken authoring these decision points and should be reviewed by
an actual EMS training officer/educator before any real use (see README).

Each template has exactly 3 decision points, 2-3 options each, and exactly
one recommended choice per point.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from app.patient_fixtures import PatientFixture
from app.protocol_library import (
    COMPETENCY_AREA_CARDIOVASCULAR,
    COMPETENCY_AREA_NEUROLOGY,
    COMPETENCY_AREA_RESPIRATORY,
    COMPETENCY_AREA_TRAUMA,
    citation,
)

CaseType = Literal["cardiac", "trauma", "respiratory", "stroke"]


@dataclass(frozen=True)
class DecisionPointDef:
    point_id: str
    prompt: str
    options: list[str]
    recommended_choice: str
    competency_area: str
    protocol_reference: str
    note: str


@dataclass(frozen=True)
class ScenarioTemplate:
    case_type: CaseType
    competency_area: str
    decision_points: list[DecisionPointDef]


_CARDIAC_TEMPLATE = ScenarioTemplate(
    case_type="cardiac",
    competency_area=COMPETENCY_AREA_CARDIOVASCULAR,
    decision_points=[
        DecisionPointDef(
            point_id="dp_1",
            prompt="Initial assessment priority?",
            options=["12-lead ECG first", "Full set of vitals first", "Immediate transport, assess en route"],
            recommended_choice="12-lead ECG first",
            competency_area=COMPETENCY_AREA_CARDIOVASCULAR,
            protocol_reference=citation(COMPETENCY_AREA_CARDIOVASCULAR, "Chest pain, Acute Coronary Syndrome"),
            note="Vitals are important but should not delay ECG acquisition in a classic ACS presentation.",
        ),
        DecisionPointDef(
            point_id="dp_2",
            prompt="Medication management for this presentation?",
            options=["Aspirin per protocol", "Withhold all medications pending physician order", "Nitroglycerin only, no aspirin"],
            recommended_choice="Aspirin per protocol",
            competency_area=COMPETENCY_AREA_CARDIOVASCULAR,
            protocol_reference=citation(COMPETENCY_AREA_CARDIOVASCULAR, "Acute Coronary Syndrome"),
            note="Absent a documented contraindication (e.g. allergy, active bleeding), aspirin should be given promptly per protocol.",
        ),
        DecisionPointDef(
            point_id="dp_3",
            prompt="Destination decision?",
            options=[
                "PCI-capable facility, notify en route",
                "Nearest hospital regardless of PCI capability",
                "Delay transport for a repeat 12-lead on scene",
            ],
            recommended_choice="PCI-capable facility, notify en route",
            competency_area=COMPETENCY_AREA_CARDIOVASCULAR,
            protocol_reference=citation(COMPETENCY_AREA_CARDIOVASCULAR, "Acute Coronary Syndrome"),
            note="Time-critical ACS presentations benefit from early notification to a PCI-capable facility, even if it isn't the closest option.",
        ),
    ],
)

_TRAUMA_TEMPLATE = ScenarioTemplate(
    case_type="trauma",
    competency_area=COMPETENCY_AREA_TRAUMA,
    decision_points=[
        DecisionPointDef(
            point_id="dp_1",
            prompt="Approaching the scene?",
            options=["Confirm scene safety and mechanism of injury before approach", "Approach and treat immediately", "Wait for police regardless of dispatch information"],
            recommended_choice="Confirm scene safety and mechanism of injury before approach",
            competency_area=COMPETENCY_AREA_TRAUMA,
            protocol_reference=citation(COMPETENCY_AREA_TRAUMA, "Trauma Overview"),
            note="Scene safety and mechanism of injury assessment come before patient contact, even when dispatch information suggests urgency.",
        ),
        DecisionPointDef(
            point_id="dp_2",
            prompt="Patient develops absent breath sounds on one side with tracheal deviation. Next step?",
            options=["Needle decompression", "Supplemental O2 and reassess in 5 minutes", "Transport without intervention"],
            recommended_choice="Needle decompression",
            competency_area=COMPETENCY_AREA_TRAUMA,
            protocol_reference=citation(COMPETENCY_AREA_TRAUMA, "Chest Trauma"),
            note="Signs of tension pneumothorax (absent breath sounds, tracheal deviation) require immediate needle decompression, not a watch-and-wait approach.",
        ),
        DecisionPointDef(
            point_id="dp_3",
            prompt="Uncontrolled hemorrhage from a lower-extremity wound. Management?",
            options=["Apply a tourniquet", "Continued direct pressure indefinitely", "Elevate the limb only"],
            recommended_choice="Apply a tourniquet",
            competency_area=COMPETENCY_AREA_TRAUMA,
            protocol_reference=citation(COMPETENCY_AREA_TRAUMA, "Bleeding"),
            note="Uncontrolled extremity hemorrhage not responding to direct pressure calls for early tourniquet application, not prolonged manual pressure.",
        ),
    ],
)

_RESPIRATORY_TEMPLATE = ScenarioTemplate(
    case_type="respiratory",
    competency_area=COMPETENCY_AREA_RESPIRATORY,
    decision_points=[
        DecisionPointDef(
            point_id="dp_1",
            prompt="Patient in respiratory distress with audible wheezing. Initial treatment?",
            options=["Nebulized bronchodilator", "Nasal cannula at 2L only", "Immediate intubation"],
            recommended_choice="Nebulized bronchodilator",
            competency_area=COMPETENCY_AREA_RESPIRATORY,
            protocol_reference=citation(COMPETENCY_AREA_RESPIRATORY, "Lower airway disease: Asthma, COPD"),
            note="A nebulized bronchodilator addresses the underlying bronchospasm; low-flow nasal cannula alone doesn't, and intubation is premature without first trying less invasive management.",
        ),
        DecisionPointDef(
            point_id="dp_2",
            prompt="Patient is tiring, with poor air movement despite treatment. Next step?",
            options=["Begin BVM-assisted ventilations", "Continue nebulizer only", "Increase nasal cannula flow only"],
            recommended_choice="Begin BVM-assisted ventilations",
            competency_area=COMPETENCY_AREA_RESPIRATORY,
            protocol_reference=citation(COMPETENCY_AREA_RESPIRATORY, "Respiratory distress/failure/arrest"),
            note="A tiring patient with poor air movement is progressing toward respiratory failure and needs assisted ventilation, not more of the same treatment.",
        ),
        DecisionPointDef(
            point_id="dp_3",
            prompt="Transport decision?",
            options=["Prompt transport with early notification to the receiving facility", "Delay for a full secondary assessment on scene", "Transport without further reassessment"],
            recommended_choice="Prompt transport with early notification to the receiving facility",
            competency_area=COMPETENCY_AREA_RESPIRATORY,
            protocol_reference=citation(COMPETENCY_AREA_RESPIRATORY, "Respiratory distress/failure/arrest"),
            note="A patient trending toward respiratory failure needs prompt transport and early notification, not a prolonged on-scene assessment or unmonitored transport.",
        ),
    ],
)

_STROKE_TEMPLATE = ScenarioTemplate(
    case_type="stroke",
    competency_area=COMPETENCY_AREA_NEUROLOGY,
    decision_points=[
        DecisionPointDef(
            point_id="dp_1",
            prompt="Patient has facial droop and slurred speech. Initial priority?",
            options=["Stroke screen and determine last-known-well time", "Wait to gather family history first", "Transport with no stroke screen or last-known-well time"],
            recommended_choice="Stroke screen and determine last-known-well time",
            competency_area=COMPETENCY_AREA_NEUROLOGY,
            protocol_reference=citation(COMPETENCY_AREA_NEUROLOGY, "Stroke"),
            note="A validated stroke screen and an accurate last-known-well time are time-critical and directly affect receiving-facility treatment decisions.",
        ),
        DecisionPointDef(
            point_id="dp_2",
            prompt="Point-of-care glucose is critically low. Management?",
            options=["Treat the hypoglycemia before assuming stroke", "Ignore the glucose result and transport as a stroke", "Re-check the glucose only, no treatment"],
            recommended_choice="Treat the hypoglycemia before assuming stroke",
            competency_area=COMPETENCY_AREA_NEUROLOGY,
            protocol_reference=citation(COMPETENCY_AREA_NEUROLOGY, "Decreased level of responsiveness"),
            note="Hypoglycemia is a well-known stroke mimic and is rapidly correctable -- it should be treated, not assumed away in favor of a stroke diagnosis.",
        ),
        DecisionPointDef(
            point_id="dp_3",
            prompt="Destination decision?",
            options=[
                "Nearest stroke-designated center, notify en route",
                "Nearest hospital regardless of stroke designation",
                "Delay transport for a full neuro exam on scene",
            ],
            recommended_choice="Nearest stroke-designated center, notify en route",
            competency_area=COMPETENCY_AREA_NEUROLOGY,
            protocol_reference=citation(COMPETENCY_AREA_NEUROLOGY, "Stroke"),
            note="Routing to a stroke-designated facility with early notification shortens time to treatment; a detailed neuro exam belongs at the receiving facility, not delaying transport on scene.",
        ),
    ],
)

TEMPLATES: dict[CaseType, ScenarioTemplate] = {
    "cardiac": _CARDIAC_TEMPLATE,
    "trauma": _TRAUMA_TEMPLATE,
    "respiratory": _RESPIRATORY_TEMPLATE,
    "stroke": _STROKE_TEMPLATE,
}

_ONSET_PHRASES = ["onset 10 minutes ago", "onset 15 minutes ago", "onset 25 minutes ago", "onset just before the 911 call"]

_PRESENTATION_BUILDERS: dict[CaseType, str] = {
    "cardiac": "{age}-year-old {sex}, diaphoretic, reports crushing chest pain radiating to the jaw, {onset}.",
    "trauma": "{age}-year-old {sex}, restrained driver in a motor vehicle collision, reports abdominal and lower-extremity pain, {onset}.",
    "respiratory": "{age}-year-old {sex}, audible wheezing and accessory muscle use, reports progressive shortness of breath, {onset}.",
    "stroke": "{age}-year-old {sex}, right-sided facial droop and slurred speech noted by a bystander, {onset}.",
}


def build_presentation(case_type: CaseType, fixture: PatientFixture, rng: random.Random) -> str:
    onset = rng.choice(_ONSET_PHRASES)
    return _PRESENTATION_BUILDERS[case_type].format(age=fixture.age, sex=fixture.sex, onset=onset)


def get_template(case_type: CaseType) -> ScenarioTemplate:
    return TEMPLATES[case_type]
