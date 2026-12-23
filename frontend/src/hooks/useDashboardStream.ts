import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Alert } from "../api/types";
import { reconnectingSocket } from "./reconnectingSocket";

export function useDashboardStream() {
  const [alertsById, setAlertsById] = useState<Record<string, Alert>>({});
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    return reconnectingSocket(api.dashboardStreamUrl(), setConnected, (data) => {
      const alert: Alert = JSON.parse(data);
      setAlertsById((prev) => ({ ...prev, [alert.alert_id]: alert }));
    });
  }, []);

  const alerts = Object.values(alertsById).sort(
    (a, b) => new Date(b.generated_at).getTime() - new Date(a.generated_at).getTime(),
  );

  return { alerts, connected };
}
