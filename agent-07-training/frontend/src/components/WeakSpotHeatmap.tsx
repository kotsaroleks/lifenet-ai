import type { HeatmapRow } from "../api/types";

const COMPETENCY_AREAS = ["Medicine: Cardiovascular", "Trauma", "Medicine: Respiratory", "Medicine: Neurology"];

function cellColor(score: number | null): string {
  if (score === null) return "bg-slate-800 text-slate-600";
  if (score >= 80) return "bg-emerald-600/70 text-emerald-50";
  if (score >= 50) return "bg-amber-600/70 text-amber-50";
  return "bg-red-600/70 text-red-50";
}

export function WeakSpotHeatmap({ rows }: { rows: HeatmapRow[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-xs">
        <thead>
          <tr>
            <th className="p-2 text-left text-slate-400">Trainee</th>
            {COMPETENCY_AREAS.map((area) => (
              <th key={area} className="p-2 text-left text-slate-400">
                {area}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.trainee_id}>
              <td className="p-2 font-mono text-slate-300">{row.trainee_id}</td>
              {COMPETENCY_AREAS.map((area) => {
                const score = row.competency_scores[area] ?? null;
                return (
                  <td key={area} className={`p-2 text-center ${cellColor(score)}`}>
                    {score === null ? "—" : `${score.toFixed(0)}%`}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
