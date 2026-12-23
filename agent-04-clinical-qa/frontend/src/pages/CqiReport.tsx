import { useState } from "react";
import { api } from "../api/client";
import { MeasureBar } from "../components/MeasureBar";
import { useCqiReport } from "../hooks/useCqiReport";

const MEASURE_LABELS: Record<string, string> = {
  fmc_to_ecg_10min: "First Medical Contact → 12-Lead ECG ≤ 10 min",
  aspirin_stemi: "Aspirin Administered for Suspected STEMI",
  stroke_on_scene_15min: "On-Scene Time ≤ 15 min (Stroke)",
  stroke_prehospital_notification: "Prehospital Notification (Stroke)",
  arrest_call_to_compressions_150s: "Call → First Compressions ≤ 150s (Arrest)",
};

export function CqiReport() {
  const [period, setPeriod] = useState<"latest" | "all">("latest");
  const { report, loading, error, refresh } = useCqiReport(period);
  const [exporting, setExporting] = useState(false);

  async function handleExport() {
    setExporting(true);
    try {
      await api.downloadCqiPdf(period);
    } finally {
      setExporting(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">CQI Report</h1>
        <p className="text-sm text-slate-400">Continuous Quality Improvement summary.</p>
      </div>

      <div className="flex items-center gap-2 text-xs text-slate-400">
        <span>Period:</span>
        {(["latest", "all"] as const).map((p) => (
          <button
            key={p}
            onClick={() => setPeriod(p)}
            className={`rounded px-2 py-1 ${period === p ? "bg-slate-700 text-slate-100" : "hover:bg-slate-800"}`}
          >
            {p}
          </button>
        ))}
        <button onClick={() => refresh()} className="rounded px-2 py-1 hover:bg-slate-800">
          refresh
        </button>
      </div>

      {loading ? (
        <p className="text-sm text-slate-500">Loading…</p>
      ) : error || !report ? (
        <p className="text-sm text-slate-500">{error ?? "No report available."}</p>
      ) : (
        <>
          <div className="grid grid-cols-3 gap-3">
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-3 text-center">
              <div className="text-2xl font-semibold">{report.case_count}</div>
              <div className="text-xs text-slate-400">Cases Scored</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-3 text-center">
              <div className="text-2xl font-semibold">{report.measures_scored}</div>
              <div className="text-xs text-slate-400">Measures Scored</div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-slate-900 p-3 text-center">
              <div className="text-2xl font-semibold text-amber-400">{report.flags_requiring_review}</div>
              <div className="text-xs text-slate-400">Flags Requiring Review</div>
            </div>
          </div>

          <div className="space-y-4 rounded-lg border border-slate-800 bg-slate-900 p-4">
            <h2 className="text-sm font-semibold text-slate-200">Pass Rate by Measure</h2>
            {Object.entries(report.pass_rate_by_measure).map(([measureId, passRate]) => (
              <MeasureBar key={measureId} label={MEASURE_LABELS[measureId] ?? measureId} passRate={passRate} />
            ))}
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm">
            <h2 className="mb-2 text-sm font-semibold text-slate-200">CARES National Benchmark Context</h2>
            <p className="text-xs text-slate-500">Source: {report.benchmark_context.source}</p>
            <ul className="mt-2 space-y-1 text-slate-300">
              <li>
                Bystander CPR rate (all OHCA): {(report.benchmark_context.bystander_cpr_rate_all_ohca * 100).toFixed(1)}%
              </li>
              <li>
                Bystander CPR rate (witnessed OHCA):{" "}
                {(report.benchmark_context.bystander_cpr_rate_witnessed_ohca * 100).toFixed(1)}%
              </li>
              <li>
                Survival to discharge (EMS-treated):{" "}
                {(report.benchmark_context.survival_to_discharge_ems_treated * 100).toFixed(1)}%
              </li>
              <li>
                Favorable neurologic survival: {(report.benchmark_context.favorable_neurologic_survival * 100).toFixed(1)}%
              </li>
            </ul>
            <p className="mt-2 text-xs italic text-slate-500">{report.benchmark_context.note}</p>
          </div>

          <button
            disabled={exporting}
            onClick={handleExport}
            className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold hover:bg-sky-500 disabled:opacity-40"
          >
            {exporting ? "Exporting…" : "Export PDF"}
          </button>
        </>
      )}
    </div>
  );
}
