export type CaseType = "cardiac" | "trauma" | "respiratory" | "stroke";
export type CaseTypeRequest = CaseType | "random";
export type SessionStatus = "in_progress" | "completed";

export interface DecisionPoint {
  point_id: string;
  prompt: string;
  options: string[];
  competency_area: string;
  protocol_reference: string;
}

export interface CaseMixWeightSource {
  raw_pct: number;
  source: "real" | "estimated";
  source_label: string;
  note: string | null;
  relative_sampling_weight: number;
}

export interface Scenario {
  scenario_id: string;
  synthea_patient_ref: string;
  case_type: CaseType;
  case_mix_weight_source: CaseMixWeightSource;
  presentation: string;
  decision_points: DecisionPoint[];
}

export interface Session {
  session_id: string;
  scenario_id: string;
  trainee_id: string;
  status: SessionStatus;
  current_index: number;
  total_decision_points: number;
  next_decision_point: DecisionPoint | null;
  score_pct: number | null;
  weakest_competency_area: string | null;
  started_at: string;
  completed_at: string | null;
}

export interface FeedbackItem {
  decision_point: string;
  trainee_choice: string;
  recommended_choice: string;
  citation: string;
  note: string;
}

export interface Feedback {
  session_id: string;
  trainee_id: string;
  scenario_id: string;
  score_pct: number;
  feedback: FeedbackItem[];
  weakest_competency_area: string | null;
}

export interface CompetencyAverage {
  competency_area: string;
  average_score_pct: number;
}

export interface HeatmapRow {
  trainee_id: string;
  competency_scores: Record<string, number | null>;
}

export interface ScenarioMixCount {
  case_type: string;
  count: number;
}

export interface CohortSummary {
  cohort_id: string;
  trainee_ids: string[];
  average_score_by_competency_area: CompetencyAverage[];
  weak_spot_heatmap: HeatmapRow[];
  recently_generated_scenario_mix: ScenarioMixCount[];
}
