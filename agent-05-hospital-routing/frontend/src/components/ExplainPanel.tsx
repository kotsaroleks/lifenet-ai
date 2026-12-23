import type { RecommendResponse } from "../api/types";

interface Props {
  result: RecommendResponse;
}

export function ExplainPanel({ result }: Props) {
  const sorted = [...result.candidates].sort((a, b) => a.rank - b.rank);

  return (
    <div className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="text-sm font-semibold text-slate-200">Recommendation</h2>
      <p className="text-sm text-slate-300">{result.explain}</p>

      <div className="space-y-1.5">
        {sorted.map((c) => {
          const isRecommended = c.facility_id === result.recommendation;
          return (
            <div
              key={c.facility_id}
              className={`rounded px-3 py-2 text-xs ${
                isRecommended ? "border border-sky-500 bg-slate-800" : "border border-transparent bg-slate-800/40"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className={`font-medium ${isRecommended ? "text-sky-300" : "text-slate-200"}`}>
                  #{c.rank} {c.name}
                  {isRecommended && " — Recommended"}
                </span>
                <span className="text-slate-400">score {c.score.toFixed(2)}</span>
              </div>
              <div className="mt-1 flex flex-wrap gap-x-3 text-slate-400">
                <span>{c.drive_time_min.toFixed(0)} min drive</span>
                <span>{c.capability_match}</span>
                <span>ED occupancy {c.ed_occupancy_pct.toFixed(0)}%</span>
                {c.route_source === "haversine_fallback" && (
                  <span className="italic text-amber-400">estimated (OSRM unavailable)</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
