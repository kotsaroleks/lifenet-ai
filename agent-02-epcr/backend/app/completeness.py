"""Completeness checking against the curated NEMSIS element table.

Recomputed live every time it's called -- never cached -- so there is no drift
between what's displayed and the draft's actual current state.
"""

from __future__ import annotations

from app.nemsis_elements import NEMSIS_ELEMENTS, NemsisElement


def _applies(element: NemsisElement, has_medication: bool, has_procedure: bool) -> bool:
    if element.applies_if_medication_given and not has_medication:
        return False
    if element.applies_if_procedure_performed and not has_procedure:
        return False
    return True


def _is_populated(value: object, datatype: str) -> bool:
    if datatype == "number":
        # a legitimate 0 is populated -- only None/absent counts as missing
        return value is not None
    return value not in (None, "", [])


def compute_completeness(
    draft_elements: dict[str, object], has_medication: bool, has_procedure: bool
) -> dict:
    required = [
        e for e in NEMSIS_ELEMENTS if e.required and _applies(e, has_medication, has_procedure)
    ]
    populated = [e for e in required if _is_populated(draft_elements.get(e.element_id), e.datatype)]
    missing = [e for e in required if e not in populated]

    return {
        "required_total": len(required),
        "populated": len(populated),
        "missing": [f"{e.element_id} ({e.label})" for e in missing],
    }
