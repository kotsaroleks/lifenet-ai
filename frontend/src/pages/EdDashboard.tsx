import { AlertCard } from "../components/AlertCard";
import { useDashboardStream } from "../hooks/useDashboardStream";

export function EdDashboard() {
  const { alerts, connected } = useDashboardStream();

  return (
    <div className="mx-auto max-w-3xl space-y-4 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">ED Dashboard</h1>
        <span className={connected ? "text-xs text-emerald-400" : "text-xs text-red-400"}>
          {connected ? "● live" : "○ connecting…"}
        </span>
      </div>

      {alerts.length === 0 && (
        <p className="text-sm text-slate-500">No alerts yet. Start a run from the Ambulance View.</p>
      )}

      <div className="space-y-4">
        {alerts.map((alert) => (
          <AlertCard key={alert.alert_id} alert={alert} />
        ))}
      </div>
    </div>
  );
}
