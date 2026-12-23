export type Scenario = "STEMI" | "Stroke" | "Neither";

export type ReviewAction = "accept" | "edit" | "reject";

export interface VitalsPayload {
  heart_rate_bpm: number;
  spo2_pct: number;
  resp_rate_bpm: number;
  bp_systolic: number;
  bp_diastolic: number;
}

export interface EcgSource {
  dataset: string;
  record_id: string;
}

export interface StreamFrame {
  run_id: string;
  unit_id: string;
  timestamp: string;
  vitals: VitalsPayload;
  ecg_lead_ii_mv: number[];
  source: EcgSource;
}

export interface PatientSnapshot {
  age_estimate: string;
  sex: "M" | "F";
  chief_complaint: string;
}

export interface ExplainFlags {
  ecg_flags: string[];
  vitals_flags: string[];
}

export type ReviewerStatus = "pending" | "accepted" | "edited" | "rejected";

export interface Alert {
  alert_id: string;
  run_id: string;
  generated_at: string;
  suspected_condition: string;
  confidence: number;
  eta_minutes: number;
  patient_snapshot: PatientSnapshot;
  recommended_pathway: string;
  reviewer_status: ReviewerStatus;
  reviewer_notes: string | null;
  explain: ExplainFlags;
  reviewed_at: string | null;
}

export interface RunStartResponse {
  run_id: string;
  unit_id: string;
  eta_minutes: number;
  started_at: string;
}

export interface RunStatusResponse {
  run_id: string;
  scenario: Scenario;
  status: "running" | "stopped";
  started_at: string;
  unit_id: string;
  eta_minutes: number;
  latest_vitals: VitalsPayload | null;
}

export interface ReviewRequest {
  action: ReviewAction;
  notes?: string;
  suspected_condition?: string;
  recommended_pathway?: string;
}
