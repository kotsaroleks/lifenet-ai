import { useState } from "react";
import { api } from "../api/client";
import type { Alert, ReviewAction } from "../api/types";
import { LatencyBadge } from "./LatencyBadge";

const BADGE_STYLES: Record<string, string> = {
  STEMI: "bg-red-600 text-white",
  "Stroke-suspect": "bg-purple-600 text-white",
  Routine: "bg-slate-600 text-white",
};

interface Props {
  alert: Alert;
}

export function AlertCard({ alert }: Props) {
  const [editing, setEditing] = useState(false);
  const [notes, setNotes] = useState("");
  const [pathway, setPathway] = useState(alert.recommended_pathway);
  const [busy, setBusy] = useState(false);

  const isFinal = alert.reviewer_status !== "pending";

  async function review(action: ReviewAction) {
    setBusy(true);
    try {
      await api.reviewAlert(alert.alert_id, {
        action,
        notes: notes || undefined,
        recommended_pathway: action === "edit" ? pathway : undefined,
      });
    } finally {
      setBusy(false);
      setEditing(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900 p-4 shadow-lg">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <span
            className={`rounded-full px-3 py-1 text-xs font-semibold ${
              BADGE_STYLES[alert.suspected_condition] ?? BADGE_STYLES.Routine
            }`}
          >
            {alert.suspected_condition}
          </span>
          <span className="text-xs text-slate-400">confidence {(alert.confidence * 100).toFixed(0)}%</span>
        </div>
        <LatencyBadge runId={alert.run_id} generatedAt={alert.generated_at} />
      </div>

      <div className="mt-3 grid grid-cols-2 gap-2 text-sm text-slate-300 sm:grid-cols-4">
        <div>
          <span className="text-slate-500">ETA</span> {alert.eta_minutes} min
        </div>
        <div>
          <span className="text-slate-500">Age</span> {alert.patient_snapshot.age_estimate}
        </div>
        <div>
          <span className="text-slate-500">Sex</span> {alert.patient_snapshot.sex}
        </div>
        <div className="col-span-2 sm:col-span-1">
          <span className="text-slate-500">Run</span> {alert.run_id}
        </div>
      </div>

      <p className="mt-2 text-sm text-slate-300">{alert.patient_snapshot.chief_complaint}</p>
      <p className="mt-1 text-sm font-medium text-slate-100">{alert.recommended_pathway}</p>

      <div className="mt-3 flex flex-wrap gap-1.5">
        {[...alert.explain.ecg_flags, ...alert.explain.vitals_flags].map((flag) => (
          <span key={flag} className="rounded-full border border-slate-700 px-2 py-0.5 text-[11px] text-slate-300">
            {flag}
          </span>
        ))}
      </div>

      {isFinal ? (
        <div className="mt-4 rounded-lg border border-emerald-800 bg-emerald-950/40 p-3 text-sm">
          {alert.reviewer_status === "accepted" && (
            <span className="font-semibold text-emerald-400">
              Cath Lab Activated ✓ {alert.reviewed_at && new Date(alert.reviewed_at).toLocaleTimeString()}
            </span>
          )}
          {alert.reviewer_status === "rejected" && <span className="font-semibold text-red-400">Rejected</span>}
          {alert.reviewer_status === "edited" && (
            <span className="font-semibold text-amber-400">
              Edited &amp; activated {alert.reviewed_at && new Date(alert.reviewed_at).toLocaleTimeString()}
            </span>
          )}
          {alert.reviewer_notes && <p className="mt-1 text-slate-400">{alert.reviewer_notes}</p>}
        </div>
      ) : editing ? (
        <div className="mt-4 space-y-2 rounded-lg border border-slate-700 p-3">
          <input
            className="w-full rounded bg-slate-800 px-2 py-1 text-sm"
            value={pathway}
            onChange={(e) => setPathway(e.target.value)}
            placeholder="Recommended pathway"
          />
          <textarea
            className="w-full rounded bg-slate-800 px-2 py-1 text-sm"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Notes"
          />
          <div className="flex gap-2">
            <button
              disabled={busy}
              onClick={() => review("edit")}
              className="rounded bg-amber-600 px-3 py-1 text-sm font-medium disabled:opacity-40"
            >
              Save &amp; Activate
            </button>
            <button
              disabled={busy}
              onClick={() => setEditing(false)}
              className="rounded border border-slate-600 px-3 py-1 text-sm"
            >
              Cancel
            </button>
          </div>
        </div>
      ) : (
        <div className="mt-4 flex gap-2">
          <button
            disabled={busy}
            onClick={() => review("accept")}
            className="rounded bg-emerald-600 px-3 py-1.5 text-sm font-semibold hover:bg-emerald-500 disabled:opacity-40"
          >
            Accept &amp; Activate
          </button>
          <button
            disabled={busy}
            onClick={() => setEditing(true)}
            className="rounded border border-slate-600 px-3 py-1.5 text-sm disabled:opacity-40"
          >
            Edit
          </button>
          <button
            disabled={busy}
            onClick={() => review("reject")}
            className="rounded border border-red-800 px-3 py-1.5 text-sm text-red-400 disabled:opacity-40"
          >
            Reject
          </button>
        </div>
      )}
    </div>
  );
}
