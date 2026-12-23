import type { CapacityHistoryPoint, Hospital, RecommendResponse, SuspectedCondition, TickResponse } from "./types";

// Accessed either directly on this agent's own ports (dev/prod), or proxied
// under /agent-05/ behind a shared reverse proxy (e.g. for an internet demo).
// Direct access keeps using the built-in localhost backend URL; proxied
// access derives the API base from the current page's own origin, so a
// single build works unmodified in both cases.
const DIRECT_PORTS = new Set(["3004", "5177"]);
const AGENT_PREFIX = "/agent-05";

function isDirectAccess(): boolean {
  return typeof window === "undefined" || DIRECT_PORTS.has(window.location.port);
}

const API_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8051"
  : `${window.location.origin}${AGENT_PREFIX}/api`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    throw new Error(`${init?.method ?? "GET"} ${path} failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getHospitals(): Promise<Hospital[]> {
    return request("/v1/network/hospitals");
  },
  getCapacityHistory(facilityId: string): Promise<CapacityHistoryPoint[]> {
    return request(`/v1/network/hospitals/${facilityId}/capacity-history`);
  },
  recommend(location: { lat: number; lon: number }, suspectedCondition: SuspectedCondition): Promise<RecommendResponse> {
    return request("/v1/routing/recommend", {
      method: "POST",
      body: JSON.stringify({ location, suspected_condition: suspectedCondition }),
    });
  },
  tick(): Promise<TickResponse> {
    return request("/v1/simulator/tick", { method: "POST" });
  },
};
