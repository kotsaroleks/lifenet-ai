import { useState } from "react";
import { useIncidents } from "../hooks/useIncidents";
import { useTelemetryStream } from "../hooks/useTelemetryStream";
import { FlowVolumeChart } from "../components/FlowVolumeChart";
import { AnomalyScoreChart } from "../components/AnomalyScoreChart";
import { IncidentQueue } from "../components/IncidentQueue";
import { IncidentDetail } from "../components/IncidentDetail";
import { InjectAttackControl } from "../components/InjectAttackControl";
import type { Incident } from "../api/types";

export function SocDashboard() {
  const { incidents, loading, upsertIncident, ack } = useIncidents();
  const { connected, flows } = useTelemetryStream(upsertIncident);
  const [selected, setSelected] = useState<Incident | null>(null);

  const openCount = incidents.filter((i) => i.status === "open").length;

  return (
    <div className="mx-auto max-w-5xl space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">SOC Dashboard</h1>
          <p className="text-sm text-slate-400">Live Gateway/Server flow telemetry &amp; anomaly detection.</p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${connected ? "bg-emerald-900 text-emerald-300" : "bg-red-900 text-red-300"}`}>
          {connected ? "● Live" : "○ Reconnecting…"}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="mb-2 text-sm font-semibold text-slate-200">Flow Volume</h2>
          <FlowVolumeChart flows={flows} />
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="mb-2 text-sm font-semibold text-slate-200">Anomaly Score Trend</h2>
          <AnomalyScoreChart flows={flows} />
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="md:col-span-2 rounded-lg border border-slate-800 bg-slate-900 p-4">
          <h2 className="mb-2 text-sm font-semibold text-slate-200">
            Incident Queue {openCount > 0 && <span className="text-red-400">({openCount} open)</span>}
          </h2>
          {loading ? <p className="text-sm text-slate-500">Loading…</p> : <IncidentQueue incidents={incidents} onSelect={setSelected} />}
        </div>
        <InjectAttackControl />
      </div>

      {selected && (
        <IncidentDetail
          incident={incidents.find((i) => i.incident_id === selected.incident_id) ?? selected}
          onClose={() => setSelected(null)}
          onAck={async (id) => {
            await ack(id);
          }}
        />
      )}
    </div>
  );
}
