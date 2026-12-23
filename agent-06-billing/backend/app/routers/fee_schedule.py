from fastapi import APIRouter, HTTPException

from app import fee_schedule as fee_schedule_module
from app.schemas import FeeScheduleEntryOut

router = APIRouter()


@router.get("/v1/fee-schedule/{hcpcs_code}", response_model=FeeScheduleEntryOut)
async def get_fee_schedule_entry(hcpcs_code: str) -> FeeScheduleEntryOut:
    entry = fee_schedule_module.lookup(hcpcs_code.upper())
    if entry is None:
        raise HTTPException(status_code=404, detail="Unknown HCPCS code")
    return FeeScheduleEntryOut(
        hcpcs_code=entry.hcpcs_code,
        description=entry.description,
        rate_type=entry.rate_type,
        allowed_amount_usd=entry.allowed_amount_usd,
        fee_schedule_year=entry.fee_schedule_year,
        contractor=entry.contractor,
        locality=entry.locality,
        gpci=entry.gpci,
    )
