export type FirmwareStatus = "current" | "one_behind" | "two_behind_noncompliant";
export type DeviceStatus = "green" | "amber" | "red";
export type CapacityDataSource = "observed" | "extrapolated";
export type TicketStatus = "open" | "acknowledged";

export interface DeviceSummary {
  device_id: string;
  unit_assignment: string;
  status: DeviceStatus;
  overall_risk_score: number;
  days_to_threshold: number | null;
  firmware_status: FirmwareStatus;
  cycle_count: number;
  capacity_pct_of_rated: number;
  self_test_result: "PASS" | "FAIL";
}

export interface TelemetryPoint {
  cycle_number: number;
  capacity_pct_of_rated: number;
  data_source: CapacityDataSource;
}

export interface ProjectedPoint {
  cycle_number: number;
  capacity_pct_of_rated: number;
}

export interface SelfTestEvent {
  timestamp: string;
  result: "PASS" | "FAIL";
  sensor_profile_ref: string;
  flags: string[];
}

export interface DeviceDetail {
  device_id: string;
  unit_assignment: string;
  status: DeviceStatus;
  overall_risk_score: number;
  source_trajectory: string;
  cycle_count: number;
  days_to_threshold: number | null;
  battery_history: TelemetryPoint[];
  projected_trend: ProjectedPoint[];
  self_test_history: SelfTestEvent[];
  firmware_version: string;
  firmware_status: FirmwareStatus;
}

export interface Ticket {
  ticket_id: string;
  device_id: string;
  created_at: string;
  reason: string;
  detail: string;
  risk_score: number;
  recommended_action: string;
  status: TicketStatus;
  acknowledged_at: string | null;
}

export interface TickResult {
  tick_number: number;
  devices_updated: number;
  new_tickets: Ticket[];
  status_counts: Record<DeviceStatus, number>;
}
