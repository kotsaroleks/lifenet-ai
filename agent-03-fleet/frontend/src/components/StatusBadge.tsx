import type { DeviceStatus } from "../api/types";

const STYLES: Record<DeviceStatus, string> = {
  green: "bg-emerald-600 text-white",
  amber: "bg-amber-500 text-black",
  red: "bg-red-600 text-white",
};

const LABELS: Record<DeviceStatus, string> = {
  green: "Healthy",
  amber: "Watch",
  red: "At Risk",
};

export function StatusBadge({ status }: { status: DeviceStatus }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${STYLES[status]}`}>{LABELS[status]}</span>
  );
}
