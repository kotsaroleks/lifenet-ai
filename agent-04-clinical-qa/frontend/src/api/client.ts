import type { CaseScoringResponse, CqiReportResponse, Flag, GenerateBatchResponse } from "./types";

// Accessed either directly on this agent's own ports (dev/prod), or proxied
// under /agent-04/ behind a shared reverse proxy (e.g. for an internet demo).
// Direct access keeps using the built-in localhost backend URL; proxied
// access derives the API base from the current page's own origin, so a
// single build works unmodified in both cases.
const DIRECT_PORTS = new Set(["3003", "5176"]);
const AGENT_PREFIX = "/agent-04";

function isDirectAccess(): boolean {
  return typeof window === "undefined" || DIRECT_PORTS.has(window.location.port);
}

const API_BASE_URL: string = isDirectAccess()
  ? import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8041"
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
  generateBatch(batchSize = 200): Promise<GenerateBatchResponse> {
    return request("/v1/cases/generate", { method: "POST", body: JSON.stringify({ batch_size: batchSize }) });
  },
  getCaseScoring(caseId: string): Promise<CaseScoringResponse> {
    return request(`/v1/cases/${caseId}/scoring`);
  },
  listFlags(status?: string): Promise<Flag[]> {
    const query = status ? `?status=${status}` : "";
    return request(`/v1/flags${query}`);
  },
  reviewFlag(flagId: string, status: "justified" | "deviation_confirmed", notes: string): Promise<Flag> {
    return request(`/v1/flags/${flagId}/review`, { method: "POST", body: JSON.stringify({ status, notes: notes || null }) });
  },
  getCqiReport(period = "latest"): Promise<CqiReportResponse> {
    return request(`/v1/reports/cqi?period=${period}`);
  },
  async downloadCqiPdf(period = "latest"): Promise<void> {
    const res = await fetch(`${API_BASE_URL}/v1/reports/cqi?period=${period}&format=pdf`);
    if (!res.ok) {
      throw new Error(`PDF export failed: ${res.status}`);
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `${period}-cqi-report.pdf`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
  },
};
