import { Link } from "react-router-dom";
import type { DeviceSummary } from "../api/types";
import { StatusBadge } from "./StatusBadge";

const BORDER_BY_STATUS: Record<string, string> = {
  green: "border-emerald-800",
  amber: "border-amber-600",
  red: "border-red-600",
};

const FIRMWARE_LABELS: Record<string, string> = {
  current: "Firmware current",
  one_behind: "Firmware 1 behind",
  two_behind_noncompliant: "Firmware non-compliant",
};

export function DeviceTile({ device }: { device: DeviceSummary }) {
  return (
    <Link
      to={`/device/${device.device_id}`}
      className={`block rounded-lg border bg-slate-900 p-3 transition hover:border-sky-500 ${BORDER_BY_STATUS[device.status]}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="font-semibold">{device.unit_assignment}</div>
          <div className="text-xs text-slate-500">{device.device_id}</div>
        </div>
        <StatusBadge status={device.status} />
      </div>
      <div className="mt-2 text-xs text-slate-400">
        Capacity {device.capacity_pct_of_rated.toFixed(1)}% · Cycle {device.cycle_count}
      </div>
      {device.status !== "green" && device.days_to_threshold !== null && (
        <div className="mt-1 text-sm font-semibold text-amber-400">
          {Math.max(0, Math.round(device.days_to_threshold))}d to predicted failure
        </div>
      )}
      <div className="mt-1 text-[11px] text-slate-500">{FIRMWARE_LABELS[device.firmware_status]}</div>
    </Link>
  );
}
