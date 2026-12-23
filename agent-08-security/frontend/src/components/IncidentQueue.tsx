import type { Incident } from "../api/types";
import { IncidentCard } from "./IncidentCard";

interface Props {
  incidents: Incident[];
  onSelect: (incident: Incident) => void;
}

export function IncidentQueue({ incidents, onSelect }: Props) {
  if (incidents.length === 0) {
    return <p className="text-sm text-slate-500">No incidents — calm baseline monitoring.</p>;
  }

  return (
    <div className="space-y-2">
      {incidents.map((incident) => (
        <IncidentCard key={incident.incident_id} incident={incident} onClick={() => onSelect(incident)} />
      ))}
    </div>
  );
}
