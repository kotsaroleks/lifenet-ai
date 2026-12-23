import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Alert } from "../api/types";

export function useDashboardStream() {
  const [alertsById, setAlertsById] = useState<Record<string, Alert>>({});
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const ws = new WebSocket(api.dashboardStreamUrl());
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onerror = () => setConnected(false);
    ws.onmessage = (event) => {
      const alert: Alert = JSON.parse(event.data);
      setAlertsById((prev) => ({ ...prev, [alert.alert_id]: alert }));
    };
    return () => ws.close();
  }, []);

  const alerts = Object.values(alertsById).sort(
    (a, b) => new Date(b.generated_at).getTime() - new Date(a.generated_at).getTime(),
  );

  return { alerts, connected };
}
