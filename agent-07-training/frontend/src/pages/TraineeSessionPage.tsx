import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useScenario } from "../hooks/useScenario";
import { useSession } from "../hooks/useSession";
import { DecisionPointCard } from "../components/DecisionPointCard";
import { SessionTimer } from "../components/SessionTimer";
import type { CaseTypeRequest } from "../api/types";

const CASE_TYPE_OPTIONS: { label: string; value: CaseTypeRequest }[] = [
  { label: "Random (case-mix weighted)", value: "random" },
  { label: "Cardiac — Chest Pain", value: "cardiac" },
  { label: "Trauma", value: "trauma" },
  { label: "Respiratory", value: "respiratory" },
  { label: "Stroke", value: "stroke" },
];

export function TraineeSessionPage() {
  const [caseType, setCaseType] = useState<CaseTypeRequest>("random");
  const [traineeId, setTraineeId] = useState("trainee_demo_01");
  const { scenario, loading: scenarioLoading, error: scenarioError, generate } = useScenario();
  const { session, loading: sessionLoading, error: sessionError, start, decide } = useSession();
  const navigate = useNavigate();

  async function handleStart(e: React.FormEvent) {
    e.preventDefault();
    const generated = await generate(caseType, traineeId);
    if (generated) {
      await start(generated.scenario_id, traineeId);
    }
  }

  async function handleDecide(choice: string) {
    if (!session?.next_decision_point) return;
    const updated = await decide(session.next_decision_point.point_id, choice);
    if (updated?.status === "completed") {
      navigate(`/feedback/${updated.session_id}`);
    }
  }

  const loading = scenarioLoading || sessionLoading;
  const error = scenarioError || sessionError;

  return (
    <div className="mx-auto max-w-2xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">Trainee Session</h1>
        <p className="text-sm text-slate-400">Work through a scenario, one decision at a time.</p>
      </div>

      {!scenario && (
        <form onSubmit={handleStart} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
          <label className="block text-xs text-slate-400">
            Trainee ID
            <input
              value={traineeId}
              onChange={(e) => setTraineeId(e.target.value)}
              className="mt-1 w-full rounded bg-slate-800 px-2 py-1.5 text-sm text-slate-100"
            />
          </label>
          <label className="block text-xs text-slate-400">
            Scenario type
            <select
              value={caseType}
              onChange={(e) => setCaseType(e.target.value as CaseTypeRequest)}
              className="mt-1 w-full rounded bg-slate-800 px-2 py-1.5 text-sm text-slate-100"
            >
              {CASE_TYPE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>
          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold hover:bg-sky-500 disabled:opacity-40"
          >
            {loading ? "Loading…" : "Start Scenario"}
          </button>
        </form>
      )}

      {error && <p className="text-sm text-red-400">{error}</p>}

      {scenario && session && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <span className="rounded-full bg-slate-800 px-3 py-1 text-xs text-slate-400">
              {scenario.case_type} · {session.current_index}/{session.total_decision_points}
            </span>
            <SessionTimer startedAt={session.started_at} running={session.status === "in_progress"} />
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm text-slate-200">
            {scenario.presentation}
          </div>
          {session.next_decision_point && (
            <DecisionPointCard
              decisionPoint={session.next_decision_point}
              loading={sessionLoading}
              onSubmit={handleDecide}
            />
          )}
        </div>
      )}
    </div>
  );
}
