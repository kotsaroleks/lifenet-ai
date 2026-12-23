"""Real CMS CY2026 Ambulance Fee Schedule rates, ground-EMS codes only.

Loaded from the committed CSV (`data/fee_schedule_cy2026_co_locality01.csv`),
itself transcribed verbatim from the actual public CMS distribution
(cms.gov/files/zip/cy-2026-file.zip), filtered to Colorado's real
contractor/locality pair (04112 / 01, GPCI 1.064) and to ground ambulance
HCPCS codes only -- air ambulance codes (A0430/A0431/A0435/A0436) exist in
the real file too but are out of scope, matching this series' ground-EMS
domain. One representative locality is used throughout this PoC; a real
agency bills against its own single local rate anyway. See README.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

FIXTURE_PATH = Path(__file__).parent / "data" / "fee_schedule_cy2026_co_locality01.csv"

RateType = Literal["flat", "per_mile"]


@dataclass(frozen=True)
class FeeScheduleEntry:
    hcpcs_code: str
    description: str
    rate_type: RateType
    allowed_amount_usd: float
    fee_schedule_year: int
    contractor: str
    locality: str
    gpci: float


@dataclass(frozen=True)
class PricedLineItem:
    hcpcs_code: str
    description: str
    quantity: float | None
    allowed_amount_usd: float
    fee_schedule_year: int


def _load_fixture() -> dict[str, FeeScheduleEntry]:
    entries: dict[str, FeeScheduleEntry] = {}
    with FIXTURE_PATH.open(newline="") as f:
        for row in csv.DictReader(f):
            entries[row["hcpcs_code"]] = FeeScheduleEntry(
                hcpcs_code=row["hcpcs_code"],
                description=row["description"],
                rate_type=row["rate_type"],  # type: ignore[arg-type]
                allowed_amount_usd=float(row["allowed_amount_usd"]),
                fee_schedule_year=int(row["fee_schedule_year"]),
                contractor=row["contractor"],
                locality=row["locality"],
                gpci=float(row["gpci"]),
            )
    return entries


_FEE_SCHEDULE: dict[str, FeeScheduleEntry] = _load_fixture()


def lookup(hcpcs_code: str) -> FeeScheduleEntry | None:
    return _FEE_SCHEDULE.get(hcpcs_code)


def price(hcpcs_code: str, quantity: float | None = None) -> PricedLineItem | None:
    entry = lookup(hcpcs_code)
    if entry is None:
        return None
    if entry.rate_type == "per_mile":
        amount = round(entry.allowed_amount_usd * (quantity or 0.0), 2)
    else:
        amount = entry.allowed_amount_usd
    return PricedLineItem(
        hcpcs_code=entry.hcpcs_code,
        description=entry.description,
        quantity=quantity,
        allowed_amount_usd=amount,
        fee_schedule_year=entry.fee_schedule_year,
    )
