import { useState } from "react";
import { DeviceTile } from "../components/DeviceTile";
import { TickControl } from "../components/TickControl";
import { useFleet } from "../hooks/useFleet";
import type { DeviceSummary } from "../api/types";

type SortKey = "unit" | "status" | "firmware";

const STATUS_ORDER: Record<string, number> = { red: 0, amber: 1, green: 2 };

function sortDevices(devices: DeviceSummary[], key: SortKey): DeviceSummary[] {
  const sorted = [...devices];
  if (key === "unit") {
    sorted.sort((a, b) => a.unit_assignment.localeCompare(b.unit_assignment));
  } else if (key === "status") {
    sorted.sort((a, b) => STATUS_ORDER[a.status] - STATUS_ORDER[b.status]);
  } else {
    sorted.sort((a, b) => a.firmware_status.localeCompare(b.firmware_status));
  }
  return sorted;
}

export function FleetGrid() {
  const { devices, tickNumber, loading, tick } = useFleet();
  const [sortKey, setSortKey] = useState<SortKey>("status");

  const sorted = sortDevices(devices, sortKey);
  const counts = devices.reduce(
    (acc, d) => {
      acc[d.status] += 1;
      return acc;
    },
    { green: 0, amber: 0, red: 0 } as Record<string, number>,
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">Fleet Grid</h1>
        <p className="text-sm text-slate-400">Fleet-wide device status at a glance.</p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <TickControl tickNumber={tickNumber} onTick={tick} />
        <div className="flex items-center gap-3 text-sm">
          <span className="text-emerald-400">{counts.green} healthy</span>
          <span className="text-amber-400">{counts.amber} watch</span>
          <span className="text-red-400">{counts.red} at risk</span>
        </div>
      </div>

      <div className="flex items-center gap-2 text-xs text-slate-400">
        <span>Sort by:</span>
        {(["status", "unit", "firmware"] as SortKey[]).map((key) => (
          <button
            key={key}
            onClick={() => setSortKey(key)}
            className={`rounded px-2 py-1 ${sortKey === key ? "bg-slate-700 text-slate-100" : "hover:bg-slate-800"}`}
          >
            {key}
          </button>
        ))}
      </div>

      {loading ? (
        <p className="text-sm text-slate-500">Loading fleet…</p>
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {sorted.map((device) => (
            <DeviceTile key={device.device_id} device={device} />
          ))}
        </div>
      )}
    </div>
  );
}
