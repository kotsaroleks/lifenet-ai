import type { ScenarioMixCount } from "../api/types";

export function RecentScenarioMixList({ mix }: { mix: ScenarioMixCount[] }) {
  if (mix.length === 0) {
    return <p className="text-sm text-slate-500">No scenarios generated yet.</p>;
  }

  const total = mix.reduce((sum, m) => sum + m.count, 0);

  return (
    <div className="space-y-1.5">
      {mix.map((m) => (
        <div key={m.case_type} className="flex items-center gap-2 text-sm">
          <span className="w-24 shrink-0 capitalize text-slate-300">{m.case_type}</span>
          <div className="h-2 flex-1 rounded-full bg-slate-800">
            <div
              className="h-2 rounded-full bg-sky-500"
              style={{ width: `${(m.count / total) * 100}%` }}
            />
          </div>
          <span className="w-8 shrink-0 text-right text-slate-400">{m.count}</span>
        </div>
      ))}
    </div>
  );
}
