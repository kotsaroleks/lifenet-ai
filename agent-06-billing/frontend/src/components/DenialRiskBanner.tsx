import type { DenialRiskFlag } from "../api/types";

const RISK_STYLES: Record<string, string> = {
  high: "border-red-600 bg-red-950/40 text-red-200",
  medium: "border-amber-600 bg-amber-950/40 text-amber-200",
  low: "border-slate-600 bg-slate-800/40 text-slate-300",
};

export function DenialRiskBanner({ flag }: { flag: DenialRiskFlag }) {
  return (
    <div className={`rounded-lg border px-3 py-2 text-sm ${RISK_STYLES[flag.risk]}`}>
      <div className="flex items-center justify-between gap-2">
        <span className="font-semibold">{flag.carc_category}</span>
        <span className="rounded-full bg-black/20 px-2 py-0.5 text-[10px] uppercase tracking-wide">{flag.risk}</span>
      </div>
      <p className="mt-1 text-xs opacity-90">{flag.detail}</p>
    </div>
  );
}
