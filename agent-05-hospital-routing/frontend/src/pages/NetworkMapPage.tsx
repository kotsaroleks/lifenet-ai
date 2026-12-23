import { useState } from "react";
import { useHospitalNetwork } from "../hooks/useHospitalNetwork";
import { useRoutingRecommendation } from "../hooks/useRoutingRecommendation";
import { useCapacityHistory } from "../hooks/useCapacityHistory";
import { NetworkMap } from "../components/NetworkMap";
import { IncomingPatientForm } from "../components/IncomingPatientForm";
import { ExplainPanel } from "../components/ExplainPanel";
import { TickControl } from "../components/TickControl";
import { CapacityTrendChart } from "../components/CapacityTrendChart";

export function NetworkMapPage() {
  const { hospitals, tickNumber, loading: hospitalsLoading, tick } = useHospitalNetwork();
  const { result, loading: recommendLoading, error, submit } = useRoutingRecommendation();
  const [selectedFacilityId, setSelectedFacilityId] = useState<string | null>(null);
  const { history } = useCapacityHistory(selectedFacilityId, tickNumber);

  const selectedHospital = hospitals.find((h) => h.facility_id === selectedFacilityId) ?? null;

  return (
    <div className="flex h-[calc(100vh-56px)] w-full">
      <div className="w-80 shrink-0 space-y-4 overflow-y-auto border-r border-slate-800 bg-slate-950 p-4">
        <TickControl tickNumber={tickNumber} onTick={tick} />

        <IncomingPatientForm loading={recommendLoading} onSubmit={submit} />
        {error && <p className="text-sm text-red-400">{error}</p>}
        {result && <ExplainPanel result={result} />}

        {selectedHospital && (
          <div className="space-y-2 rounded-lg border border-slate-800 bg-slate-900 p-4">
            <h2 className="text-sm font-semibold text-slate-200">{selectedHospital.name}</h2>
            <p className="text-xs text-slate-400">Capacity trend (synthetic)</p>
            {history.length > 0 ? (
              <CapacityTrendChart history={history} />
            ) : (
              <p className="text-xs text-slate-500">
                No history yet — click "Advance Capacity Tick" to generate some.
              </p>
            )}
          </div>
        )}
      </div>

      <div className="flex-1">
        {hospitalsLoading ? (
          <div className="flex h-full items-center justify-center text-slate-500">Loading network…</div>
        ) : (
          <NetworkMap
            hospitals={hospitals}
            candidates={result?.candidates}
            recommendedFacilityId={result?.recommendation ?? null}
            originLocation={result?.patient_context.current_location ?? null}
            onHospitalClick={setSelectedFacilityId}
          />
        )}
      </div>
    </div>
  );
}
