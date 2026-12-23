export type ScenarioTemplate = "chest_pain" | "mvc_trauma" | "fall" | "respiratory_distress" | "stroke";

export type CallStatus = "open" | "cleared";
export type VitalsSource = "live" | "reference_only";

export interface Span {
  start: number;
  end: number;
  label: string;
  text: string;
}

export interface StartCallRequest {
  scenario_template: ScenarioTemplate;
  patient_ref?: string;
  vitals_timeline_ref?: string;
}

export interface StartCallResponse {
  call_id: string;
  unit_id: string;
  transcript: string;
  spans: Span[];
}

export interface NemsisElementMeta {
  element_id: string;
  section: string;
  label: string;
  required: boolean;
  datatype: "string" | "number" | "coded" | "list" | "datetime";
}

export interface CompletenessReport {
  required_total: number;
  populated: number;
  missing: string[];
}

export interface PcrDraftResponse {
  call_id: string;
  pcr_draft_id: string;
  status: CallStatus;
  transcript: string;
  spans: Span[];
  nemsis_elements: Record<string, unknown>;
  nemsis_element_meta: NemsisElementMeta[];
  narrative_draft: string;
  completeness: CompletenessReport;
  vitals_source: VitalsSource;
}

export interface ClearCallResponse {
  call_id: string;
  status: CallStatus;
  completeness: CompletenessReport;
}

export interface ClearCallError {
  required_total: number;
  populated: number;
  missing: string[];
}
