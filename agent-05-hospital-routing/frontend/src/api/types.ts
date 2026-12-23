export type SuspectedCondition = "stroke" | "STEMI" | "trauma";
export type RouteSource = "osrm" | "haversine_fallback";

export interface Capabilities {
  stroke_center_level: string | null;
  cath_lab: boolean;
  trauma_level: string | null;
}

export interface SimulatedCapacity {
  ed_occupancy_pct: number;
  icu_beds_available: number;
  updated_at: string;
}

export interface Hospital {
  facility_id: string;
  name: string;
  lat: number;
  lon: number;
  cms_overall_rating: number | null;
  has_emergency_department: boolean;
  capabilities: Capabilities;
  simulated_capacity: SimulatedCapacity;
}

export interface CapacityHistoryPoint {
  tick_number: number;
  ed_occupancy_pct: number;
  icu_beds_available: number;
  timestamp: string;
}

export interface Candidate {
  facility_id: string;
  name: string;
  drive_time_min: number;
  route_source: RouteSource;
  geometry: [number, number][] | null;
  capability_match: string;
  ed_occupancy_pct: number;
  score: number;
  rank: number;
}

export interface RecommendResponse {
  request_id: string;
  patient_context: {
    suspected_condition: SuspectedCondition;
    current_location: { lat: number; lon: number };
  };
  candidates: Candidate[];
  recommendation: string;
  explain: string;
}

export interface TickResponse {
  tick_number: number;
  hospitals: { facility_id: string; ed_occupancy_pct: number; icu_beds_available: number }[];
}
