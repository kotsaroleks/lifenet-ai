"""Closed-PCR retrieval. A named call_id is fetched from Agent 02 or fails
loudly; synthetic data is generated only when the caller asks for it ("new" or
blank), so a typo can never turn into a priced claim.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal
from urllib.parse import quote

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


class CallNotFoundError(Exception):
    pass


class CallNotClearedError(Exception):
    pass


class PcrSourceUnavailableError(Exception):
    pass


async def _request_agent02_pcr(call_id: str) -> tuple[int, dict]:
    async with httpx.AsyncClient(timeout=settings.agent02_fetch_timeout_s) as client:
        resp = await client.get(f"{settings.agent02_base_url}/v1/calls/{quote(call_id, safe='')}/pcr-draft")
        return resp.status_code, resp.json() if resp.status_code == 200 else {}


async def _fetch_agent02_pcr(call_id: str) -> dict:
    try:
        status_code, body = await _request_agent02_pcr(call_id)
    except (httpx.HTTPError, ValueError) as exc:
        raise PcrSourceUnavailableError(call_id) from exc
    if status_code == 404:
        raise CallNotFoundError(call_id)
    if status_code != 200:
        raise PcrSourceUnavailableError(call_id)
    if body.get("status") != "cleared":
        raise CallNotClearedError(call_id)
    return body


def explicit_call_id(requested_call_id: str | None) -> str | None:
    """None for a blank request or the "new" sentinel, which both ask for a synthetic PCR."""
    normalized = (requested_call_id or "").strip()
    return normalized if normalized and normalized.lower() != "new" else None


async def get_pcr(requested_call_id: str | None) -> PcrSourceResult:
    call_id = explicit_call_id(requested_call_id)
    if call_id is not None:
        live = await _fetch_agent02_pcr(call_id)
        return PcrSourceResult(
            call_id=call_id,
            requested_call_id=requested_call_id,
            nemsis_elements=live["nemsis_elements"],
            completeness=CompletenessInfo(**live["completeness"]),
            source="agent02_live",
        )

    call_id, elements, completeness = pcr_generator.generate_closed_pcr()
    return PcrSourceResult(
        call_id=call_id,
        requested_call_id=requested_call_id,
        nemsis_elements=elements,
        completeness=completeness,
        source="synthetic",
    )
