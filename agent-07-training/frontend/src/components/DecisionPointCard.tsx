import { useState } from "react";
import type { DecisionPoint } from "../api/types";

interface Props {
  decisionPoint: DecisionPoint;
  loading: boolean;
  onSubmit: (choice: string) => void;
}

export function DecisionPointCard({ decisionPoint, loading, onSubmit }: Props) {
  const [selected, setSelected] = useState<string | null>(null);

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (selected) onSubmit(selected);
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
      <p className="text-sm font-semibold text-slate-200">{decisionPoint.prompt}</p>
      <div className="space-y-2">
        {decisionPoint.options.map((option) => (
          <label
            key={option}
            className={`flex cursor-pointer items-center gap-2 rounded border px-3 py-2 text-sm ${
              selected === option ? "border-sky-500 bg-slate-800" : "border-slate-700 hover:border-slate-500"
            }`}
          >
            <input
              type="radio"
              name={decisionPoint.point_id}
              value={option}
              checked={selected === option}
              onChange={() => setSelected(option)}
              className="accent-sky-500"
            />
            {option}
          </label>
        ))}
      </div>
      <button
        type="submit"
        disabled={loading || !selected}
        className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold hover:bg-sky-500 disabled:opacity-40"
      >
        {loading ? "Submitting…" : "Submit"}
      </button>
    </form>
  );
}
