"""Dual-source closed-PCR retrieval: best-effort real fetch from Agent 02's
live backend, with a fully standalone synthetic fallback.

The Agent 02 fetch mirrors `agent-02-epcr/backend/app/vitals_client.py`'s
contract exactly: a single async function wrapping one httpx.AsyncClient
call, never raises, returns None on any failure (non-200 status, wrong
status, connection refused, timeout) so the caller can fall back cleanly.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

import httpx

from app import pcr_generator
from app.config import settings
from app.pcr_generator import CompletenessInfo

PcrSource = Literal["agent02_live", "synthetic"]


@dataclass(frozen=True)
class PcrSourceResult:
    call_id: str
    requested_call_id: str | None
    nemsis_elements: dict[str, Any]
    completeness: CompletenessInfo
    source: PcrSource


async def _fetch_agent02_pcr(call_id: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=settings.agent02_fetch_timeout_s) as client:
            resp = await client.get(f"{settings.agent02_base_url}/v1/calls/{call_id}/pcr-draft")
            if resp.status_code != 200:
                return None
            body = resp.json()
            if body.get("status") != "cleared":
                return None
            return body
    except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError):
        return None


async def get_pcr(requested_call_id: str | None) -> PcrSourceResult:
    normalized = (requested_call_id or "").strip()
    is_explicit_call_id = bool(normalized) and normalized.lower() != "new"

    if is_explicit_call_id:
        live = await _fetch_agent02_pcr(normalized)
        if live is not None:
            return PcrSourceResult(
                call_id=normalized,
                requested_call_id=requested_call_id,
                nemsis_elements=live["nemsis_elements"],
                completeness=CompletenessInfo(**live["completeness"]),
                source="agent02_live",
            )

    # "new"/blank always generates a genuinely fresh random PCR; a specific
    # (but unreachable/unknown/not-yet-cleared) call_id gets a deterministic
    # synthetic fallback instead, so retrying the same typo'd id is stable.
    seed = normalized if is_explicit_call_id else None
    call_id, elements, completeness = pcr_generator.generate_closed_pcr(seed=seed)
    return PcrSourceResult(
        call_id=call_id,
        requested_call_id=requested_call_id,
        nemsis_elements=elements,
        completeness=completeness,
        source="synthetic",
    )
