import type {
  ClearCallError,
  ClearCallResponse,
  PcrDraftResponse,
  StartCallRequest,
  StartCallResponse,
} from "./types";

// Accessed either directly on this agent's own ports (dev/prod), or proxied
// under /agent-02/ behind a shared reverse proxy (e.g. for an internet demo).
// Direct access keeps using the built-in localhost backend URL; proxied
// access derives the API base from the current page's own origin, so a
// single build works unmodified in both cases.
const DIRECT_PORTS = new Set(["3001", "5174"]);
const AGENT_PREFIX = "/agent-02";

function isDirectAccess(): boolean {
  return typeof window === "undefined" || DIRECT_PORTS.has(window.location.port);
}

const API_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8021"
  : `${window.location.origin}${AGENT_PREFIX}/api`;

export class ClearBlockedError extends Error {
  completeness: ClearCallError;
  constructor(completeness: ClearCallError) {
    super("Call cannot be cleared: required fields are still missing.");
    this.completeness = completeness;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    if (res.status === 409 && body?.detail?.missing) {
      throw new ClearBlockedError(body.detail);
    }
    const reason = typeof body?.detail === "string" ? body.detail : `${init?.method ?? "GET"} ${path} failed: ${res.status}`;
    throw new Error(reason);
  }
  return res.json() as Promise<T>;
}

export const api = {
  startCall(payload: StartCallRequest): Promise<StartCallResponse> {
    return request("/v1/calls/start", { method: "POST", body: JSON.stringify(payload) });
  },
  getDraft(callId: string): Promise<PcrDraftResponse> {
    return request(`/v1/calls/${callId}/pcr-draft`);
  },
  submitTranscript(callId: string, transcript: string): Promise<PcrDraftResponse> {
    return request(`/v1/calls/${callId}/transcript`, {
      method: "POST",
      body: JSON.stringify({ transcript }),
    });
  },
  editField(callId: string, elementId: string, value: unknown): Promise<PcrDraftResponse> {
    return request(`/v1/calls/${callId}/pcr-draft/field`, {
      method: "POST",
      body: JSON.stringify({ element_id: elementId, value }),
    });
  },
  clearCall(callId: string): Promise<ClearCallResponse> {
    return request(`/v1/calls/${callId}/clear`, { method: "POST" });
  },
};
