import type { VitalsPayload } from "../api/types";

function tileColorClass(value: number, low: number, high: number) {
  return value < low || value > high ? "text-red-400 border-red-900/50" : "text-emerald-400 border-slate-800";
}

interface Props {
  vitals: VitalsPayload | null;
}

export function VitalsPanel({ vitals }: Props) {
  if (!vitals) {
    return <div className="text-sm text-slate-500">Waiting for vitals…</div>;
  }

  const tiles = [
    { label: "HR", value: vitals.heart_rate_bpm, unit: "bpm", low: 60, high: 100 },
    { label: "SpO2", value: vitals.spo2_pct, unit: "%", low: 95, high: 100 },
    { label: "RR", value: vitals.resp_rate_bpm, unit: "/min", low: 12, high: 20 },
    { label: "BP", value: vitals.bp_systolic, unit: `/${vitals.bp_diastolic.toFixed(0)} mmHg`, low: 90, high: 140 },
  ];

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {tiles.map((t) => (
        <div key={t.label} className={`rounded-lg border bg-slate-900 p-3 ${tileColorClass(t.value, t.low, t.high)}`}>
          <div className="text-xs text-slate-400">{t.label}</div>
          <div className="text-2xl font-semibold">
            {t.value.toFixed(0)}
            <span className="ml-1 text-sm font-normal text-slate-400">{t.unit}</span>
          </div>
        </div>
      ))}
    </div>
  );
}
