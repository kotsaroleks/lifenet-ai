export type AttackCategory = "dos" | "probe" | "r2l" | "u2r";
export type IncidentStatus = "open" | "acknowledged";

export interface FlowMessage {
  flow_id: string;
  timestamp: string;
  src_endpoint: string;
  dst_endpoint: string;
  protocol: string;
  duration_ms: number;
  bytes_sent: number;
  bytes_received: number;
  flag_sequence: string;
  source_pattern_ref: string;
  anomaly_score: number;
}

export interface Evidence {
  flows_analyzed: number;
  anomalous_flows: number;
  anomaly_window: string;
}

export interface AuditTrailEntry {
  time: string;
  action: string;
  actor: string;
  target?: string | null;
}

export interface Incident {
  incident_id: string;
  detected_at: string;
  anomaly_type: string;
  source_pattern_refs: string[];
  affected_endpoints: string[];
  confidence: number;
  evidence: Evidence;
  audit_trail: AuditTrailEntry[];
  status: IncidentStatus;
  updated_at: string | null;
}

export type StreamMessage = { type: "flow"; data: FlowMessage } | { type: "incident"; data: Incident };
