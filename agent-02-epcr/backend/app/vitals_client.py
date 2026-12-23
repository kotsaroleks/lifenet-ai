"""Best-effort cross-agent integration with Agent 01's backend.

Never raises and never blocks call drafting: on any failure (Agent 01 not
running, wrong run_id, timeout, connection refused) this returns None and the
caller falls back to a scenario-default vitals baseline.
"""

from __future__ import annotations

import httpx

from app.config import settings


async def fetch_vitals_snapshot(run_id: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=settings.agent01_fetch_timeout_s) as client:
            resp = await client.get(f"{settings.agent01_base_url}/v1/runs/{run_id}")
            if resp.status_code != 200:
                return None
            body = resp.json()
            return body.get("latest_vitals")
    except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPError):
        return None
