import type { CompletenessReport } from "../api/types";

export function CompletenessBar({ completeness }: { completeness: CompletenessReport }) {
  const pct =
    completeness.required_total === 0
      ? 100
      : Math.round((completeness.populated / completeness.required_total) * 100);
  const complete = completeness.populated === completeness.required_total;

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
      <div className="mb-1 flex items-center justify-between text-sm">
        <span className="font-semibold text-slate-300">Completeness</span>
        <span className={complete ? "text-emerald-400" : "text-slate-300"}>
          {completeness.populated}/{completeness.required_total} required fields
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className={`h-full transition-all ${complete ? "bg-emerald-500" : "bg-amber-500"}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      {completeness.missing.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1.5">
          {completeness.missing.map((m) => (
            <span key={m} className="rounded-full border border-amber-700 px-2 py-0.5 text-[11px] text-amber-400">
              {m}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
