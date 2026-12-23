import type { Incident } from "../api/types";

interface Props {
  incident: Incident;
  onClose: () => void;
  onAck: (incidentId: string) => void;
}

export function IncidentDetail({ incident, onClose, onAck }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4" onClick={onClose}>
      <div
        className="max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-lg border border-slate-800 bg-slate-900 p-5"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between">
          <h2 className="text-lg font-semibold text-slate-100">{incident.anomaly_type}</h2>
          <button onClick={onClose} className="text-slate-500 hover:text-slate-300">
            ✕
          </button>
        </div>
        <p className="mt-1 text-xs text-slate-400">
          {incident.incident_id} · detected {new Date(incident.detected_at).toLocaleString()}
        </p>

        <div className="mt-4 space-y-1 text-sm text-slate-300">
          <div>Confidence: {(incident.confidence * 100).toFixed(1)}%</div>
          <div>Affected endpoints: {incident.affected_endpoints.join(", ")}</div>
          <div>Flows analyzed: {incident.evidence.flows_analyzed}</div>
          <div>Anomalous flows: {incident.evidence.anomalous_flows}</div>
          <div>Anomaly window: {incident.evidence.anomaly_window}</div>
        </div>

        <div className="mt-4">
          <h3 className="text-xs font-semibold uppercase text-slate-400">Source pattern references</h3>
          <div className="mt-1 flex flex-wrap gap-1">
            {incident.source_pattern_refs.map((ref) => (
              <span key={ref} className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-400">
                {ref}
              </span>
            ))}
          </div>
        </div>

        <div className="mt-4">
          <h3 className="text-xs font-semibold uppercase text-slate-400">Audit trail</h3>
          <ul className="mt-1 space-y-1 text-xs text-slate-400">
            {incident.audit_trail.map((entry, i) => (
              <li key={i}>
                <span className="font-mono text-slate-500">{entry.time}</span> — {entry.action} ({entry.actor}
                {entry.target ? ` → ${entry.target}` : ""})
              </li>
            ))}
          </ul>
        </div>

        <div className="mt-5 flex justify-end gap-2">
          {incident.status === "open" ? (
            <button
              onClick={() => onAck(incident.incident_id)}
              className="rounded bg-emerald-600 px-4 py-2 text-sm font-semibold hover:bg-emerald-500"
            >
              Acknowledge
            </button>
          ) : (
            <span className="text-sm text-emerald-400">Acknowledged</span>
          )}
        </div>
      </div>
    </div>
  );
}
