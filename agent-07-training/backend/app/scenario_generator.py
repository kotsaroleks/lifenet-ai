"""Combines a patient fixture + a scenario template + case-mix weighting into
one generated scenario. Pure/seeded -- testable without a DB."""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass
from typing import Literal

from app import case_mix, patient_fixtures, scenario_templates
from app.scenario_templates import CaseType

RequestedCaseType = CaseType | Literal["random"]


@dataclass(frozen=True)
class GeneratedScenario:
    scenario_id: str
    synthea_patient_ref: str
    case_type: CaseType
    case_mix_weight_source: dict
    presentation: str
    # Full server-side shape, including recommended_choice + note -- callers
    # that expose this to a trainee (routers) must strip those two keys via
    # public_decision_points() below.
    decision_points: list[dict]


def _new_scenario_id() -> str:
    # Deliberately NOT derived from the seeded `rng` used for content
    # generation -- a seeded rng is reused across calls in tests (e.g. two
    # generate_scenario() calls with the same seed to compare different
    # case_types), which would otherwise produce colliding scenario_ids.
    # Real uuid4() is always OS-random, matching Agent 06's pcr_generator.
    return f"scn_{uuid.uuid4().hex[:8]}"


def generate_scenario(
    requested_case_type: RequestedCaseType,
    weakest_competency_area: str | None,
    rng: random.Random,
) -> GeneratedScenario:
    resolved_case_type: CaseType = (
        case_mix.sample_case_type(weakest_competency_area, rng)
        if requested_case_type == "random"
        else requested_case_type
    )

    template = scenario_templates.get_template(resolved_case_type)
    patient_ref = rng.choice(patient_fixtures.all_patient_refs())
    fixture = patient_fixtures.get_fixture(patient_ref)
    presentation = scenario_templates.build_presentation(resolved_case_type, fixture, rng)

    weight = case_mix.CASE_MIX_WEIGHTS[resolved_case_type]
    relative_weights = case_mix.base_relative_weights()
    case_mix_weight_source = {
        "raw_pct": weight.raw_pct,
        "source": weight.source,
        "source_label": weight.source_label,
        "note": weight.note,
        "relative_sampling_weight": round(relative_weights[resolved_case_type], 4),
    }

    decision_points = [
        {
            "point_id": dp.point_id,
            "prompt": dp.prompt,
            "options": dp.options,
            "competency_area": dp.competency_area,
            "protocol_reference": dp.protocol_reference,
            "recommended_choice": dp.recommended_choice,
            "note": dp.note,
        }
        for dp in template.decision_points
    ]

    return GeneratedScenario(
        scenario_id=_new_scenario_id(),
        synthea_patient_ref=patient_ref,
        case_type=resolved_case_type,
        case_mix_weight_source=case_mix_weight_source,
        presentation=presentation,
        decision_points=decision_points,
    )


def public_decision_points(decision_points: list[dict]) -> list[dict]:
    """Strips recommended_choice/note -- never shown to a trainee before
    they've answered (matches the spec's own sample JSON, which also omits
    these fields from the generate/get scenario response)."""
    return [
        {k: v for k, v in dp.items() if k not in ("recommended_choice", "note")}
        for dp in decision_points
    ]


def shuffled_options(decision_point: dict, seed: str) -> list[str]:
    """Stored order has the recommended answer first, so it is never shown as is.
    Seeded so that one session sees a stable order."""
    options = list(decision_point["options"])
    random.Random(f"{seed}:{decision_point['point_id']}").shuffle(options)
    return options
