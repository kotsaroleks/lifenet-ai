import { ClearCallButton } from "../components/ClearCallButton";
import { CompletenessBar } from "../components/CompletenessBar";
import { PcrDraftPane } from "../components/PcrDraftPane";
import { ScenarioPicker } from "../components/ScenarioPicker";
import { TranscriptPane } from "../components/TranscriptPane";
import { useCallDraft } from "../hooks/useCallDraft";

export function CrewReview() {
  const { draft, loading, clearBlockedMissing, startCall, editField, clearCall } = useCallDraft();

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">Crew Review</h1>
        <p className="text-sm text-slate-400">Pick a call scenario to auto-draft a PCR from its transcript.</p>
      </div>

      <ScenarioPicker onStart={startCall} disabled={loading} />

      {draft && (
        <div className="space-y-4">
          <div className="text-sm text-slate-400">
            Call <span className="text-slate-200">{draft.call_id}</span>
            {" · "}
            <span className={draft.vitals_source === "live" ? "text-emerald-400" : "text-slate-500"}>
              vitals: {draft.vitals_source === "live" ? "live from Agent 01" : "not recorded"}
            </span>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <TranscriptPane transcript={draft.transcript} spans={draft.spans} />
            <PcrDraftPane
              elements={draft.nemsis_elements}
              meta={draft.nemsis_element_meta}
              onEditField={editField}
              readOnly={draft.status === "cleared"}
            />
          </div>

          <div className="rounded-lg border border-slate-800 bg-slate-900 p-4 text-sm text-slate-300">
            <h2 className="mb-1 text-sm font-semibold text-slate-300">Narrative Draft</h2>
            <p>{draft.narrative_draft}</p>
          </div>

          <CompletenessBar completeness={draft.completeness} />
          <ClearCallButton
            completeness={draft.completeness}
            status={draft.status}
            onClear={clearCall}
            blockedMissing={clearBlockedMissing}
          />
        </div>
      )}
    </div>
  );
}
