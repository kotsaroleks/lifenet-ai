import type { DeviceDetail, DeviceSummary, Ticket, TickResult } from "./types";

// Accessed either directly on this agent's own ports (dev/prod), or proxied
// under /agent-03/ behind a shared reverse proxy (e.g. for an internet demo).
// Direct access keeps using the built-in localhost backend URL; proxied
// access derives the API base from the current page's own origin, so a
// single build works unmodified in both cases.
const DIRECT_PORTS = new Set(["3002", "5175"]);
const AGENT_PREFIX = "/agent-03";

function isDirectAccess(): boolean {
  return typeof window === "undefined" || DIRECT_PORTS.has(window.location.port);
}

const API_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8031"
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
  listFleet(): Promise<DeviceSummary[]> {
    return request("/v1/fleet");
  },
  getDevice(deviceId: string): Promise<DeviceDetail> {
    return request(`/v1/fleet/${deviceId}`);
  },
  listTickets(status?: "open" | "acknowledged"): Promise<Ticket[]> {
    const query = status ? `?status=${status}` : "";
    return request(`/v1/tickets${query}`);
  },
  acknowledgeTicket(ticketId: string): Promise<Ticket> {
    return request(`/v1/tickets/${ticketId}/ack`, { method: "POST" });
  },
  tick(): Promise<TickResult> {
    return request("/v1/simulator/tick", { method: "POST" });
  },
};
