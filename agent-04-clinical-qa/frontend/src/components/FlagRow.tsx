import { Link } from "react-router-dom";
import type { Flag } from "../api/types";

const SEVERITY_STYLES: Record<string, string> = {
  urgent_review: "bg-red-600 text-white",
  review_recommended: "bg-amber-500 text-black",
};

const STATUS_STYLES: Record<string, string> = {
  pending: "text-amber-400",
  justified: "text-emerald-400",
  deviation_confirmed: "text-red-400",
};

export function FlagRow({ flag }: { flag: Flag }) {
  return (
    <Link
      to={`/flags/${flag.flag_id}`}
      className="flex items-center justify-between gap-3 rounded-lg border border-slate-800 bg-slate-900 px-4 py-3 transition hover:border-sky-500"
    >
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${SEVERITY_STYLES[flag.severity]}`}>
            {flag.severity === "urgent_review" ? "Urgent" : "Review Recommended"}
          </span>
          <span className="truncate text-sm font-medium">{flag.measure_name}</span>
        </div>
        <div className="mt-1 text-xs text-slate-500">
          Case {flag.case_id} · {new Date(flag.created_at).toLocaleDateString()}
        </div>
      </div>
      <span className={`text-xs font-semibold uppercase ${STATUS_STYLES[flag.review_status]}`}>
        {flag.review_status.replace("_", " ")}
      </span>
    </Link>
  );
}
