import type { CaseTypeRequest, CohortSummary, Feedback, Scenario, Session } from "./types";

// Accessed either directly on this agent's own ports (dev/prod), or proxied
// under /agent-07/ behind a shared reverse proxy (e.g. for an internet demo).
// Direct access keeps using the built-in localhost backend URL; proxied
// access derives the API base from the current page's own origin, so a
// single build works unmodified in both cases.
const DIRECT_PORTS = new Set(["3006", "5179"]);
const AGENT_PREFIX = "/agent-07";

function isDirectAccess(): boolean {
  return typeof window === "undefined" || DIRECT_PORTS.has(window.location.port);
}

const API_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8071"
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
  generateScenario(caseType: CaseTypeRequest, traineeId?: string): Promise<Scenario> {
    return request("/v1/scenarios/generate", {
      method: "POST",
      body: JSON.stringify({ case_type: caseType, trainee_id: traineeId || null }),
    });
  },
  getScenario(scenarioId: string): Promise<Scenario> {
    return request(`/v1/scenarios/${scenarioId}`);
  },
  startSession(scenarioId: string, traineeId: string): Promise<Session> {
    return request(`/v1/scenarios/${scenarioId}/sessions`, {
      method: "POST",
      body: JSON.stringify({ trainee_id: traineeId }),
    });
  },
  decide(sessionId: string, decisionPoint: string, choice: string): Promise<Session> {
    return request(`/v1/sessions/${sessionId}/decide`, {
      method: "POST",
      body: JSON.stringify({ decision_point: decisionPoint, choice }),
    });
  },
  getFeedback(sessionId: string): Promise<Feedback> {
    return request(`/v1/sessions/${sessionId}/feedback`);
  },
  getCohortSummary(cohortId: string): Promise<CohortSummary> {
    return request(`/v1/cohort/${cohortId}/summary`);
  },
};
