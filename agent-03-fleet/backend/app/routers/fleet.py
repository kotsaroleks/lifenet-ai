from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.battery_rul_model import get_model
from app.db import get_session
from app.fleet_simulator import seed_fleet_if_empty
from app.models_db import DeviceRow, TelemetryHistoryRow
from app.risk_scoring import assess
from app.schemas import DeviceDetail, DeviceSummary, ProjectedPoint, SelfTestEvent, TelemetryPoint

router = APIRouter()


@router.get("/v1/fleet", response_model=list[DeviceSummary])
async def list_fleet(session: AsyncSession = Depends(get_session)) -> list[DeviceSummary]:
    await seed_fleet_if_empty(session)
    result = await session.execute(select(DeviceRow))
    devices = result.scalars().all()

    summaries = []
    for device in devices:
        latest = await _latest_telemetry(session, device.device_id)
        model = get_model()
        projection = model.project(device.source_trajectory, at_cycle=device.cycle_count)
        if latest is not None:
            risk = assess(projection.days_to_threshold, 0.0, device.firmware_status)
            capacity = latest.capacity_pct_of_rated
            self_test_result = latest.self_test_result
            status = latest.status
            overall_risk_score = latest.overall_risk_score
        else:
            capacity, _ = model.capacity_at_cycle(device.source_trajectory, device.cycle_count)
            risk = assess(projection.days_to_threshold, 0.0, device.firmware_status)
            self_test_result = "PASS"
            status = risk.status
            overall_risk_score = risk.overall_risk_score

        summaries.append(
            DeviceSummary(
                device_id=device.device_id,
                unit_assignment=device.unit_assignment,
                status=status,
                overall_risk_score=overall_risk_score,
                days_to_threshold=projection.days_to_threshold,
                firmware_status=device.firmware_status,
                cycle_count=device.cycle_count,
                capacity_pct_of_rated=capacity,
                self_test_result=self_test_result,
            )
        )
    return summaries


async def _latest_telemetry(session: AsyncSession, device_id: str) -> TelemetryHistoryRow | None:
    result = await session.execute(
        select(TelemetryHistoryRow)
        .where(TelemetryHistoryRow.device_id == device_id)
        .order_by(TelemetryHistoryRow.id.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


@router.get("/v1/fleet/{device_id}", response_model=DeviceDetail)
async def get_device_detail(device_id: str, session: AsyncSession = Depends(get_session)) -> DeviceDetail:
    result = await session.execute(select(DeviceRow).where(DeviceRow.device_id == device_id))
    device = result.scalar_one_or_none()
    if device is None:
        raise HTTPException(status_code=404, detail="device not found")

    history_result = await session.execute(
        select(TelemetryHistoryRow).where(TelemetryHistoryRow.device_id == device_id).order_by(TelemetryHistoryRow.id)
    )
    history = history_result.scalars().all()

    model = get_model()
    projection = model.project(device.source_trajectory, at_cycle=device.cycle_count)
    trend_points = model.projected_trend_points(device.source_trajectory, current_cycle=device.cycle_count)

    latest = history[-1] if history else None
    if latest is not None:
        status = latest.status
        overall_risk_score = latest.overall_risk_score
    else:
        risk = assess(projection.days_to_threshold, 0.0, device.firmware_status)
        status = risk.status
        overall_risk_score = risk.overall_risk_score

    return DeviceDetail(
        device_id=device.device_id,
        unit_assignment=device.unit_assignment,
        status=status,
        overall_risk_score=overall_risk_score,
        source_trajectory=device.source_trajectory,
        cycle_count=device.cycle_count,
        days_to_threshold=projection.days_to_threshold,
        battery_history=[
            TelemetryPoint(
                cycle_number=h.cycle_count,
                capacity_pct_of_rated=h.capacity_pct_of_rated,
                data_source=h.capacity_data_source,
            )
            for h in history
        ],
        projected_trend=[ProjectedPoint(cycle_number=c, capacity_pct_of_rated=cap) for c, cap in trend_points],
        self_test_history=[
            SelfTestEvent(
                timestamp=h.timestamp,
                result=h.self_test_result,
                sensor_profile_ref=str(device.sensor_profile_ref),
                flags=h.self_test_flags,
            )
            for h in history
        ],
        firmware_version=device.firmware_version,
        firmware_status=device.firmware_status,
    )
