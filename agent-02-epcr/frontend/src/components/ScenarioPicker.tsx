import type { ScenarioTemplate } from "../api/types";

const SCENARIOS: { value: ScenarioTemplate; label: string; description: string }[] = [
  { value: "chest_pain", label: "Chest Pain", description: "Suspected ACS, aspirin given, 12-lead acquired" },
  { value: "mvc_trauma", label: "MVC Trauma", description: "High-speed collision, fentanyl given" },
  { value: "fall", label: "Fall", description: "Ground-level fall, morphine given" },
  { value: "respiratory_distress", label: "Respiratory Distress", description: "COPD exacerbation, nebulizer given" },
  { value: "stroke", label: "Stroke", description: "Cincinnati scale positive, no medication given" },
];

interface Props {
  onStart: (scenario: ScenarioTemplate) => void;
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
