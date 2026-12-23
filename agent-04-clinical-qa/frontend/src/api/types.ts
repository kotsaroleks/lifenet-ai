export type ReviewStatus = "pending" | "justified" | "deviation_confirmed";
export type Severity = "review_recommended" | "urgent_review";

export interface GenerateBatchResponse {
  batch_id: string;
  case_count: number;
  flags_created: number;
}

export interface MeasureResult {
  measure_id: string;
  measure_name: string;
  measure_source: string;
  applicable: boolean;
  result: "PASS" | "FAIL" | null;
  evidence: Record<string, unknown>;
  severity: Severity | null;
}

export interface CaseScoringResponse {
  case_id: string;
  measures: MeasureResult[];
}

export interface Flag {
  flag_id: string;
  case_id: string;
  batch_id: string;
  measure_id: string;
  measure_name: string;
  measure_source: string;
  evidence: Record<string, unknown>;
  severity: Severity;
  review_status: ReviewStatus;
  review_notes: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface CqiReportResponse {
  report_id: string;
  period: string;
  batch_id: string | null;
  case_count: number;
  measures_scored: number;
  pass_rate_by_measure: Record<string, number>;
  flags_requiring_review: number;
  benchmark_context: {
    source: string;
    note: string;
    bystander_cpr_rate_all_ohca: number;
    bystander_cpr_rate_witnessed_ohca: number;
    survival_to_discharge_ems_treated: number;
    favorable_neurologic_survival: number;
    survival_with_bystander_cpr: number;
    survival_without_bystander_cpr: number;
  };
}
