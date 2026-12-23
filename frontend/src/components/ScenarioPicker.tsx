import type { Scenario } from "../api/types";

const SCENARIOS: { value: Scenario; label: string; description: string }[] = [
  { value: "STEMI", label: "STEMI", description: "Chest pain, ST-elevation pattern" },
  { value: "Stroke", label: "Stroke", description: "Facial droop, slurred speech" },
  { value: "Neither", label: "Neither", description: "Routine transport" },
];

interface Props {
  onStart: (scenario: Scenario) => void;
  disabled: boolean;
}

export function ScenarioPicker({ onStart, disabled }: Props) {
  return (
    <div className="flex flex-wrap gap-3">
      {SCENARIOS.map((s) => (
        <button
          key={s.value}
          disabled={disabled}
          onClick={() => onStart(s.value)}
          className="rounded-lg border border-slate-700 bg-slate-900 px-4 py-3 text-left transition hover:border-sky-500 disabled:opacity-40"
        >
          <div className="font-semibold">{s.label}</div>
          <div className="text-xs text-slate-400">{s.description}</div>
        </button>
      ))}
    </div>
  );
}
