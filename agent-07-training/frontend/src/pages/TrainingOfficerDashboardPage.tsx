import { useCohortSummary } from "../hooks/useCohortSummary";
import { CompetencyBarChart } from "../components/CompetencyBarChart";
import { WeakSpotHeatmap } from "../components/WeakSpotHeatmap";
import { RecentScenarioMixList } from "../components/RecentScenarioMixList";

const DEMO_COHORT_ID = "demo_cohort_alpha";

export function TrainingOfficerDashboardPage() {
  const { summary, loading, error, refresh } = useCohortSummary(DEMO_COHORT_ID);

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Training Officer Dashboard</h1>
          <p className="text-sm text-slate-400">Cohort performance across {DEMO_COHORT_ID}.</p>
        </div>
        <button onClick={() => refresh()} className="rounded px-3 py-1.5 text-xs text-slate-400 hover:bg-slate-800">
          Refresh
        </button>
      </div>

      {loading && <p className="text-sm text-slate-500">Loading…</p>}
      {error && <p className="text-sm text-red-400">{error}</p>}

      {summary && (
        <>
          <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
            <h2 className="mb-2 text-sm font-semibold text-slate-200">Average Score by Competency Area</h2>
            <CompetencyBarChart data={summary.average_score_by_competency_area} />
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
            <h2 className="mb-2 text-sm font-semibold text-slate-200">Weak Spot Heatmap</h2>
            <WeakSpotHeatmap rows={summary.weak_spot_heatmap} />
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
            <h2 className="mb-2 text-sm font-semibold text-slate-200">Recently Generated Scenario Mix</h2>
            <RecentScenarioMixList mix={summary.recently_generated_scenario_mix} />
          </div>
        </>
      )}
    </div>
  );
}
