import { useState } from "react";
import { api } from "../api/client";
import type { RunStartResponse, Scenario } from "../api/types";
import { ECGTrace } from "../components/ECGTrace";
import { EtaCountdown } from "../components/EtaCountdown";
import { ScenarioPicker } from "../components/ScenarioPicker";
import { VitalsPanel } from "../components/VitalsPanel";
import { useRunStream } from "../hooks/useRunStream";

export function AmbulanceView() {
  const [run, setRun] = useState<RunStartResponse | null>(null);
  const [scenario, setScenario] = useState<Scenario | null>(null);
  const { latestVitals, connected, ecgBufferRef } = useRunStream(run?.run_id ?? null);

  async function handleStart(chosen: Scenario) {
    setScenario(chosen);
    const started = await api.startRun(chosen);
    setRun(started);
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">Ambulance View</h1>
        <p className="text-sm text-slate-400">Pick a scenario and start a simulated transport.</p>
      </div>

      <ScenarioPicker onStart={handleStart} disabled={!!run} />

      {run && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-4 text-sm text-slate-400">
            <span>
              Run <span className="text-slate-200">{run.run_id}</span>
            </span>
            <span>
              Unit <span className="text-slate-200">{run.unit_id}</span>
            </span>
            <span className={connected ? "text-emerald-400" : "text-red-400"}>
              {connected ? "● live" : "○ connecting…"}
            </span>
          </div>

          <div className="grid gap-4 sm:grid-cols-[2fr_1fr]">
            <VitalsPanel vitals={latestVitals} />
            <EtaCountdown startedAt={run.started_at} etaMinutes={run.eta_minutes} />
          </div>

          <ECGTrace ecgBufferRef={ecgBufferRef} scenario={scenario ?? "Neither"} />
        </div>
      )}
    </div>
  );
}
