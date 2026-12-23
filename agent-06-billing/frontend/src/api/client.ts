import type { Claim } from "./types";

// Accessed either directly on this agent's own ports (dev/prod), or proxied
// under /agent-06/ behind a shared reverse proxy (e.g. for an internet demo).
// Direct access keeps using the built-in localhost backend URL; proxied
// access derives the API base from the current page's own origin, so a
// single build works unmodified in both cases.
const DIRECT_PORTS = new Set(["3005", "5178"]);
const AGENT_PREFIX = "/agent-06";

function isDirectAccess(): boolean {
  return typeof window === "undefined" || DIRECT_PORTS.has(window.location.port);
}

const API_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8061"
  : `${window.location.origin}${AGENT_PREFIX}/api`;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.detail ?? `${init?.method ?? "GET"} ${path} failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  createClaimFromCall(callId: string): Promise<Claim> {
    return request(`/v1/claims/from-call/${encodeURIComponent(callId)}`, { method: "POST" });
  },
  getClaim(claimId: string): Promise<Claim> {
    return request(`/v1/claims/${claimId}`);
  },
  reviewClaim(claimId: string, action: "approve" | "hold", notes?: string): Promise<Claim> {
    return request(`/v1/claims/${claimId}/review`, {
      method: "POST",
      body: JSON.stringify({ action, notes: notes || null }),
    });
  },
};
