import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { DeviceDetail as DeviceDetailType } from "../api/types";
import { CapacityFadeChart } from "../components/CapacityFadeChart";
import { StatusBadge } from "../components/StatusBadge";

const FIRMWARE_LABELS: Record<string, string> = {
  current: "Current",
  one_behind: "One version behind",
  two_behind_noncompliant: "Two+ behind — non-compliant",
};

export function DeviceDetail() {
  const { deviceId } = useParams<{ deviceId: string }>();
  const [detail, setDetail] = useState<DeviceDetailType | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!deviceId) return;
    api
      .getDevice(deviceId)
      .then(setDetail)
      .catch(() => setError("Device not found"));
  }, [deviceId]);

  if (error) {
    return (
      <div className="mx-auto max-w-3xl p-6">
        <p className="text-red-400">{error}</p>
        <Link to="/" className="text-sky-400 underline">
          Back to Fleet Grid
        </Link>
      </div>
    );
  }

  if (!detail) {
    return <div className="mx-auto max-w-3xl p-6 text-slate-500">Loading…</div>;
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-6">
      <Link to="/" className="text-sm text-sky-400 underline">
        ← Back to Fleet Grid
      </Link>

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">{detail.unit_assignment}</h1>
          <p className="text-sm text-slate-400">{detail.device_id}</p>
        </div>
        <StatusBadge status={detail.status} />
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
          <div className="text-xs text-slate-400">Cycle count</div>
          <div className="text-lg font-semibold">{detail.cycle_count}</div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
          <div className="text-xs text-slate-400">Days to threshold</div>
          <div className="text-lg font-semibold">
            {detail.days_to_threshold !== null ? Math.round(detail.days_to_threshold) : "—"}
          </div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
          <div className="text-xs text-slate-400">Battery trajectory</div>
          <div className="text-lg font-semibold">{detail.source_trajectory.replace("nasa_pcoe_", "")}</div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
          <div className="text-xs text-slate-400">Firmware {detail.firmware_version}</div>
          <div className="text-sm font-semibold">{FIRMWARE_LABELS[detail.firmware_status]}</div>
        </div>
      </div>

      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <h2 className="mb-2 text-sm font-semibold text-slate-300">
          Battery Capacity Fade (real NASA PCoE data + projected trend)
        </h2>
        <CapacityFadeChart history={detail.battery_history} projected={detail.projected_trend} thresholdPct={70} />
      </div>

      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <h2 className="mb-2 text-sm font-semibold text-slate-300">Self-Test History</h2>
        {detail.self_test_history.length === 0 ? (
          <p className="text-sm text-slate-500">No self-test events yet — advance the fleet tick.</p>
        ) : (
          <div className="max-h-64 space-y-1 overflow-y-auto text-sm">
            {[...detail.self_test_history].reverse().map((event, i) => (
              <div key={i} className="flex items-center justify-between border-b border-slate-800 py-1">
                <span className="text-slate-400">{new Date(event.timestamp).toLocaleTimeString()}</span>
                <span className={event.result === "PASS" ? "text-emerald-400" : "text-red-400"}>
                  {event.result}
                </span>
                <span className="text-xs text-slate-500">{event.flags.join(", ") || "no flags"}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
