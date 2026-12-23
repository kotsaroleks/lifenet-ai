"""Call/PCR-draft orchestration -- mirrors Agent 01's run_manager.py pattern,
but backed entirely by SQLite (no in-memory streaming state needed, since this
PoC is pure request/response, not a live stream).
"""

from __future__ import annotations

import math
import random
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.completeness import compute_completeness
from app.models_db import CallRow, PcrDraftRevisionRow, PcrDraftRow
from app.nemsis_elements import NEMSIS_ELEMENTS, get_element
from app.patient_fixtures import get_fixture
from app.pcr_engine import draft_pcr
from app.schemas import CompletenessReport, NemsisElementMeta, PcrDraftResponse, SpanModel
from app.scenario_templates import SCENARIO_TEMPLATE_IDS, render_transcript
from app.transcript_parser import parse_transcript
from app.vitals_client import fetch_vitals_snapshot

_DEFAULT_PATIENT_BY_TEMPLATE = {
    "chest_pain": "synthea_pt_004821",
    "mvc_trauma": "synthea_pt_002214",
    "fall": "synthea_pt_007733",
    "respiratory_distress": "synthea_pt_005560",
    "stroke": "synthea_pt_006102",
}

_ELEMENT_META = [
    NemsisElementMeta(
        element_id=e.element_id, section=e.section, label=e.label, required=e.required, datatype=e.datatype
    )
    for e in NEMSIS_ELEMENTS
]


class CallNotFoundError(Exception):
    pass


class CallClosedError(Exception):
    pass


class InvalidFieldError(Exception):
    pass


class UnknownScenarioError(Exception):
    pass


class UnknownPatientError(Exception):
    pass


def _new_call_id() -> str:
    return f"call_{uuid.uuid4().hex[:6]}"


def _new_draft_id() -> str:
    return f"pcr_{uuid.uuid4().hex[:6]}"


async def _get_call_row(session: AsyncSession, call_id: str) -> CallRow:
    result = await session.execute(select(CallRow).where(CallRow.call_id == call_id))
    row = result.scalar_one_or_none()
    if row is None:
        raise CallNotFoundError(call_id)
    return row


async def _get_open_call_row(session: AsyncSession, call_id: str) -> CallRow:
    row = await _get_call_row(session, call_id)
    if row.status == "cleared":
        raise CallClosedError(call_id)
    return row


def _keep_revision(session: AsyncSession, draft_row: PcrDraftRow) -> None:
    session.add(
        PcrDraftRevisionRow(
            call_id=draft_row.call_id,
            nemsis_elements=dict(draft_row.nemsis_elements),
            narrative_draft=draft_row.narrative_draft,
            replaced_at=datetime.now(timezone.utc),
        )
    )


def _coerce_value(element_id: str, value: Any) -> Any:
    element = get_element(element_id)
    if element is None:
        raise InvalidFieldError(f"unknown element_id: {element_id}")
    if element.datatype != "number" or value is None or value == "":
        return value
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InvalidFieldError(f"{element_id} expects a number")
    if not math.isfinite(number):
        raise InvalidFieldError(f"{element_id} expects a number")
    return int(number) if number.is_integer() else number


async def _get_draft_row(session: AsyncSession, call_id: str) -> PcrDraftRow:
    result = await session.execute(select(PcrDraftRow).where(PcrDraftRow.call_id == call_id))
    row = result.scalar_one_or_none()
    if row is None:
        raise CallNotFoundError(call_id)
    return row


async def _draft_and_persist(session: AsyncSession, call_row: CallRow, transcript: str) -> PcrDraftRow:
    fixture = get_fixture(call_row.patient_ref)
    parsed = parse_transcript(transcript)

    vitals_snapshot = (
        await fetch_vitals_snapshot(call_row.vitals_timeline_ref) if call_row.vitals_timeline_ref else None
    )
    elements, narrative = draft_pcr(
        parsed=parsed,
        fixture=fixture,
        call_metadata=call_row.call_metadata,
        vitals_timeline_ref=call_row.vitals_timeline_ref,
        vitals_snapshot=vitals_snapshot,
    )

    call_row.transcript = transcript
    call_row.spans = [span.__dict__ for span in parsed.spans]

    result = await session.execute(select(PcrDraftRow).where(PcrDraftRow.call_id == call_row.call_id))
    draft_row = result.scalar_one_or_none()
    if draft_row is None:
        draft_row = PcrDraftRow(pcr_draft_id=_new_draft_id(), call_id=call_row.call_id)
        session.add(draft_row)
    else:
        _keep_revision(session, draft_row)

    draft_row.nemsis_elements = elements
    draft_row.narrative_draft = narrative
    draft_row.vitals_source = "live" if vitals_snapshot else "reference_only"
    draft_row.updated_at = datetime.now(timezone.utc)

    await session.commit()
    return draft_row


async def start_call(
    session: AsyncSession,
    scenario_template: str,
    patient_ref: str | None,
    vitals_timeline_ref: str | None,
) -> tuple[CallRow, PcrDraftRow]:
    if scenario_template not in SCENARIO_TEMPLATE_IDS:
        raise UnknownScenarioError(scenario_template)

    rng = random.Random()
    resolved_patient_ref = patient_ref or _DEFAULT_PATIENT_BY_TEMPLATE[scenario_template]
    fixture = get_fixture(resolved_patient_ref)
    if fixture is None:
        raise UnknownPatientError(resolved_patient_ref)

    rendered = render_transcript(scenario_template, fixture, rng=rng)

    call_row = CallRow(
        call_id=_new_call_id(),
        scenario_template=scenario_template,
        patient_ref=resolved_patient_ref,
        unit_id=rendered.unit_id,
        vitals_timeline_ref=vitals_timeline_ref or "",
        transcript=rendered.text,
        spans=[],
        call_metadata=rendered.call_metadata.as_dict(),
        status="open",
        created_at=datetime.now(timezone.utc),
    )
    session.add(call_row)
    await session.commit()

    draft_row = await _draft_and_persist(session, call_row, rendered.text)
    return call_row, draft_row


async def submit_transcript(session: AsyncSession, call_id: str, transcript: str) -> tuple[CallRow, PcrDraftRow]:
    call_row = await _get_open_call_row(session, call_id)
    draft_row = await _draft_and_persist(session, call_row, transcript)
    return call_row, draft_row


async def get_draft(session: AsyncSession, call_id: str) -> tuple[CallRow, PcrDraftRow]:
    call_row = await _get_call_row(session, call_id)
    draft_row = await _get_draft_row(session, call_id)
    return call_row, draft_row


async def edit_field(session: AsyncSession, call_id: str, element_id: str, value: Any) -> tuple[CallRow, PcrDraftRow]:
    call_row = await _get_open_call_row(session, call_id)
    draft_row = await _get_draft_row(session, call_id)

    value = _coerce_value(element_id, value)
    _keep_revision(session, draft_row)
    elements = dict(draft_row.nemsis_elements)
    elements[element_id] = value
    draft_row.nemsis_elements = elements
    draft_row.updated_at = datetime.now(timezone.utc)
    await session.commit()
    return call_row, draft_row


def completeness_for(call_row: CallRow, draft_row: PcrDraftRow) -> dict:
    parsed = parse_transcript(call_row.transcript)
    has_medication = len(parsed.medications) > 0
    has_procedure = parsed.ecg_finding is not None
    return compute_completeness(draft_row.nemsis_elements, has_medication, has_procedure)


async def clear_call(session: AsyncSession, call_id: str) -> tuple[CallRow, dict]:
    call_row = await _get_call_row(session, call_id)
    draft_row = await _get_draft_row(session, call_id)
    completeness = completeness_for(call_row, draft_row)
    if call_row.status == "cleared":
        return call_row, completeness

    if completeness["populated"] == completeness["required_total"]:
        call_row.status = "cleared"
        call_row.cleared_at = datetime.now(timezone.utc)
        await session.commit()

    return call_row, completeness


def element_meta() -> list[NemsisElementMeta]:
    return _ELEMENT_META


def build_draft_response(call_row: CallRow, draft_row: PcrDraftRow) -> PcrDraftResponse:
    completeness = completeness_for(call_row, draft_row)
    return PcrDraftResponse(
        call_id=call_row.call_id,
        pcr_draft_id=draft_row.pcr_draft_id,
        status=call_row.status,
        transcript=call_row.transcript,
        spans=[SpanModel(**span) for span in call_row.spans],
        nemsis_elements=draft_row.nemsis_elements,
        nemsis_element_meta=element_meta(),
        narrative_draft=draft_row.narrative_draft,
        completeness=CompletenessReport(**completeness),
        vitals_source=draft_row.vitals_source,
    )
