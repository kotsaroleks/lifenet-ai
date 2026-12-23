import type { Incident } from "../api/types";

function severityColor(confidence: number): string {
  if (confidence >= 0.9) return "border-red-600 bg-red-950/30";
  if (confidence >= 0.75) return "border-amber-600 bg-amber-950/30";
  return "border-yellow-700 bg-yellow-950/20";
}

function severityLabel(confidence: number): string {
  if (confidence >= 0.9) return "Critical";
  if (confidence >= 0.75) return "High";
  return "Medium";
}

interface Props {
  incident: Incident;
  onClick: () => void;
}

export function IncidentCard({ incident, onClick }: Props) {
  return (
    <button
      onClick={onClick}
      className={`w-full rounded-lg border p-3 text-left text-sm ${severityColor(incident.confidence)}`}
    >
      <div className="flex items-center justify-between">
        <span className="font-semibold text-slate-100">{incident.anomaly_type}</span>
        <span className="text-xs font-bold uppercase text-slate-300">{severityLabel(incident.confidence)}</span>
      </div>
      <div className="mt-1 text-xs text-slate-400">
        {incident.affected_endpoints.join(", ")} · confidence {(incident.confidence * 100).toFixed(0)}%
      </div>
      <div className="mt-1 text-xs text-slate-500">
        {incident.status === "open" ? "Open" : "Acknowledged"} · {incident.evidence.anomalous_flows} anomalous flows
      </div>
    </button>
  );
}
