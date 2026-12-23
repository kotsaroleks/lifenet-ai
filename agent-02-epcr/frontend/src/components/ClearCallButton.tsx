import type { CallStatus, CompletenessReport } from "../api/types";

interface Props {
  completeness: CompletenessReport;
  status: CallStatus;
  onClear: () => Promise<void>;
  blockedMissing: string[] | null;
}

export function ClearCallButton({ completeness, status, onClear, blockedMissing }: Props) {
  const complete = completeness.populated === completeness.required_total;

  if (status === "cleared") {
    return (
      <div className="rounded-lg border border-emerald-800 bg-emerald-950/40 p-3 text-sm font-semibold text-emerald-400">
        Call Cleared ✓
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <button
        disabled={!complete}
        onClick={onClear}
        className={`w-full rounded-lg px-4 py-2 text-sm font-semibold transition ${
          complete ? "bg-emerald-600 hover:bg-emerald-500" : "cursor-not-allowed bg-slate-800 text-slate-500"
        }`}
      >
        {complete
          ? "Clear Call"
          : `Clear Call (${completeness.required_total - completeness.populated} fields remaining)`}
      </button>
      {blockedMissing && (
        <p className="text-xs text-red-400">Cannot clear — still missing: {blockedMissing.join(", ")}</p>
      )}
    </div>
  );
}
