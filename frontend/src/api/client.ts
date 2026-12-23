import type { Alert, ReviewRequest, RunStartResponse, RunStatusResponse, Scenario } from "./types";

// Accessed either directly on this agent's own ports (dev/prod), or proxied
// under /agent-01/ behind a shared reverse proxy (e.g. for an internet demo).
// Direct access keeps using the built-in localhost backend URL; proxied
// access derives the API/WS base from the current page's own origin, so a
// single build works unmodified in both cases.
const DIRECT_PORTS = new Set(["3000", "5173"]);
const AGENT_PREFIX = "/agent-01";

function isDirectAccess(): boolean {
  return typeof window === "undefined" || DIRECT_PORTS.has(window.location.port);
}

const API_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8010"
  : `${window.location.origin}${AGENT_PREFIX}/api`;

const WS_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_WS_BASE_URL ?? "ws://localhost:8010"
  : `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}${AGENT_PREFIX}/api`;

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
  startRun(scenario: Scenario): Promise<RunStartResponse> {
    return request("/v1/runs/start", { method: "POST", body: JSON.stringify({ scenario }) });
  },
  getRun(runId: string): Promise<RunStatusResponse> {
    return request(`/v1/runs/${runId}`);
  },
  getAlert(runId: string): Promise<Alert | null> {
    return request<Alert>(`/v1/alerts/${runId}`).catch(() => null);
  },
  reviewAlert(alertId: string, payload: ReviewRequest): Promise<Alert> {
    return request(`/v1/alerts/${alertId}/review`, { method: "POST", body: JSON.stringify(payload) });
  },
  runStreamUrl(runId: string): string {
    return `${WS_BASE_URL}/v1/runs/${runId}/stream`;
  },
  dashboardStreamUrl(): string {
    return `${WS_BASE_URL}/v1/dashboard/stream`;
  },
};
