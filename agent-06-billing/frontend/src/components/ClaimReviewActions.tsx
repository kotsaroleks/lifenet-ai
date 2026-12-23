import { useState } from "react";
import type { Claim } from "../api/types";

interface Props {
  claim: Claim;
  onApprove: () => Promise<void>;
  onHold: (notes: string) => Promise<void>;
}

export function ClaimReviewActions({ claim, onApprove, onHold }: Props) {
  const [notes, setNotes] = useState(claim.review_notes ?? "");
  const [showHoldNotes, setShowHoldNotes] = useState(false);
  const [busy, setBusy] = useState(false);

  const isTerminal = claim.status !== "ready_for_review";

  if (isTerminal) {
    return (
      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <div
          className={`text-sm font-semibold ${
            claim.status === "approved" ? "text-emerald-400" : "text-amber-400"
          }`}
        >
          {claim.status === "approved" ? "Approved" : "Needs Documentation"}
          {claim.reviewed_at && ` — ${new Date(claim.reviewed_at).toLocaleString()}`}
        </div>
        {claim.review_notes && <p className="mt-1 text-sm text-slate-300">{claim.review_notes}</p>}
      </div>
    );
  }

  async function handleApprove() {
    setBusy(true);
    try {
      await onApprove();
    } finally {
      setBusy(false);
    }
  }

  async function handleHold() {
    if (!notes.trim()) return;
    setBusy(true);
    try {
      await onHold(notes.trim());
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="text-sm font-semibold text-slate-200">Claim Review</h2>
      {showHoldNotes && (
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          placeholder="Missing documentation this claim needs before it can be filed (required)"
          rows={3}
          className="w-full rounded bg-slate-800 px-3 py-2 text-sm"
        />
      )}
      <div className="flex gap-2">
        <button
          disabled={busy}
          onClick={handleApprove}
          className="rounded bg-emerald-600 px-3 py-1.5 text-sm font-semibold hover:bg-emerald-500 disabled:opacity-40"
        >
          Approve
        </button>
        <button
          disabled={busy || (showHoldNotes && !notes.trim())}
          onClick={() => (showHoldNotes ? handleHold() : setShowHoldNotes(true))}
          className="rounded bg-amber-600 px-3 py-1.5 text-sm font-semibold hover:bg-amber-500 disabled:opacity-40"
        >
          Hold
        </button>
      </div>
    </div>
  );
}
