export type PcrSource = "agent02_live" | "synthetic";
export type ClaimStatus = "ready_for_review" | "approved" | "needs_documentation";
export type Risk = "low" | "medium" | "high";

export interface LineItem {
  hcpcs_code: string;
  description: string;
  quantity: number | null;
  allowed_amount_usd: number;
  fee_schedule_year: number;
  source_nemsis_field: string;
  mileage_source: "estimated" | null;
}

export interface DenialRiskFlag {
  carc_category: string;
  detail: string;
  risk: Risk;
}

export interface Claim {
  claim_id: string;
  call_id: string;
  requested_call_id: string | null;
  pcr_source: PcrSource;
  line_items: LineItem[];
  total_allowed_usd: number;
  denial_risk_flags: DenialRiskFlag[];
  status: ClaimStatus;
  review_notes: string | null;
  reviewed_at: string | null;
  created_at: string;
}
