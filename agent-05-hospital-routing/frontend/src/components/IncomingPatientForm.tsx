import { useState } from "react";
import type { SuspectedCondition } from "../api/types";

const SCENARIOS: { label: string; value: SuspectedCondition }[] = [
  { label: "Stroke", value: "stroke" },
  { label: "STEMI (heart attack)", value: "STEMI" },
  { label: "Trauma", value: "trauma" },
];

const START_LOCATIONS: { label: string; lat: number; lon: number }[] = [
  { label: "Downtown Denver", lat: 39.7392, lon: -104.9903 },
  { label: "Aurora", lat: 39.7294, lon: -104.8319 },
  { label: "Lakewood", lat: 39.7047, lon: -105.0814 },
  { label: "Boulder", lat: 40.015, lon: -105.2705 },
  { label: "Highlands Ranch", lat: 39.5539, lon: -104.9689 },
  { label: "Thornton", lat: 39.868, lon: -104.9719 },
];

interface Props {
  loading: boolean;
  onSubmit: (location: { lat: number; lon: number }, condition: SuspectedCondition) => void;
}

export function IncomingPatientForm({ loading, onSubmit }: Props) {
  const [condition, setCondition] = useState<SuspectedCondition>("stroke");
  const [locationIndex, setLocationIndex] = useState(0);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const loc = START_LOCATIONS[locationIndex];
    onSubmit({ lat: loc.lat, lon: loc.lon }, condition);
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="text-sm font-semibold text-slate-200">New Incoming Patient</h2>

      <label className="block text-xs text-slate-400">
        Suspected condition
        <select
          value={condition}
          onChange={(e) => setCondition(e.target.value as SuspectedCondition)}
          className="mt-1 w-full rounded bg-slate-800 px-2 py-1.5 text-sm text-slate-100"
        >
          {SCENARIOS.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
      </label>

      <label className="block text-xs text-slate-400">
        Starting location
        <select
          value={locationIndex}
          onChange={(e) => setLocationIndex(Number(e.target.value))}
          className="mt-1 w-full rounded bg-slate-800 px-2 py-1.5 text-sm text-slate-100"
        >
          {START_LOCATIONS.map((loc, i) => (
            <option key={loc.label} value={i}>
              {loc.label}
            </option>
          ))}
        </select>
      </label>

      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold hover:bg-sky-500 disabled:opacity-40"
      >
        {loading ? "Finding best-fit hospital…" : "Get Routing Recommendation"}
      </button>
    </form>
  );
}
