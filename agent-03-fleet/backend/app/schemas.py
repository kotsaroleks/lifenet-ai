from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

FirmwareStatus = Literal["current", "one_behind", "two_behind_noncompliant"]
DeviceStatus = Literal["green", "amber", "red"]
CapacityDataSource = Literal["observed", "extrapolated"]
TicketStatus = Literal["open", "acknowledged"]


class DeviceSummary(BaseModel):
    device_id: str
    unit_assignment: str
    status: DeviceStatus
    overall_risk_score: float
    days_to_threshold: float | None
    firmware_status: FirmwareStatus
    cycle_count: int
    capacity_pct_of_rated: float
    self_test_result: Literal["PASS", "FAIL"]


class TelemetryPoint(BaseModel):
    cycle_number: int
    capacity_pct_of_rated: float
    data_source: CapacityDataSource


class ProjectedPoint(BaseModel):
    cycle_number: float
    capacity_pct_of_rated: float


class SelfTestEvent(BaseModel):
    timestamp: datetime
    result: Literal["PASS", "FAIL"]
    sensor_profile_ref: str
    flags: list[str]


class DeviceDetail(BaseModel):
    device_id: str
    unit_assignment: str
    status: DeviceStatus
    overall_risk_score: float
    source_trajectory: str
    cycle_count: int
    days_to_threshold: float | None
    battery_history: list[TelemetryPoint]
    projected_trend: list[ProjectedPoint]
    self_test_history: list[SelfTestEvent]
    firmware_version: str
    firmware_status: FirmwareStatus


class Ticket(BaseModel):
    ticket_id: str
    device_id: str
    created_at: datetime
    reason: str
    detail: str
    risk_score: float
    recommended_action: str
    status: TicketStatus
    acknowledged_at: datetime | None = None


class TickResult(BaseModel):
    tick_number: int
    devices_updated: int
    new_tickets: list[Ticket]
    status_counts: dict[str, int]
