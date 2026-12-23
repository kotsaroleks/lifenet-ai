import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Incident } from "../api/types";

export function useIncidents() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listIncidents()
      .then(setIncidents)
      .finally(() => setLoading(false));
  }, []);

  function upsertIncident(incident: Incident) {
    setIncidents((prev) => {
      const idx = prev.findIndex((i) => i.incident_id === incident.incident_id);
      if (idx === -1) return [incident, ...prev];
      const next = [...prev];
      next[idx] = incident;
      return next;
    });
  }

  async function ack(incidentId: string) {
    const updated = await api.ackIncident(incidentId);
    upsertIncident(updated);
    return updated;
  }

  return { incidents, loading, upsertIncident, ack };
}
