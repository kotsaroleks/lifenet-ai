import { useState } from "react";
import type { Flag } from "../api/types";

const SUGGESTED_NOTES = [
  "Reviewed with crew; delay explained by scene safety hold.",
  "Consistent with documented patient complexity; no action needed.",
  "Discussed at CQI huddle; protocol refresher scheduled for crew.",
  "Confirmed with dispatch log; timestamp entry error, not a true deviation.",
  "Deviation confirmed; added to individual crew member's remediation plan.",
  "Pattern noted across multiple calls this quarter; escalating to training officer.",
];

interface Props {
  flag: Flag;
  onReview: (flagId: string, status: "justified" | "deviation_confirmed", notes: string) => Promise<void>;
}

export function ReviewActionPanel({ flag, onReview }: Props) {
  const [notes, setNotes] = useState(flag.review_notes ?? "");
  const [busy, setBusy] = useState(false);

  const isReviewed = flag.review_status !== "pending";

  async function submit(status: "justified" | "deviation_confirmed") {
    setBusy(true);
    try {
      await onReview(flag.flag_id, status, notes);
    } finally {
      setBusy(false);
    }
  }

  if (isReviewed) {
    return (
      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <div
          className={`text-sm font-semibold ${
            flag.review_status === "justified" ? "text-emerald-400" : "text-red-400"
          }`}
        >
          {flag.review_status === "justified" ? "Justified" : "Deviation Confirmed"}
          {flag.reviewed_at && ` — ${new Date(flag.reviewed_at).toLocaleString()}`}
        </div>
        {flag.review_notes && <p className="mt-1 text-sm text-slate-300">{flag.review_notes}</p>}
      </div>
    );
  }

  return (
    <div className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="text-sm font-semibold text-slate-200">Physician Review</h2>
      <textarea
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        placeholder="Notes (optional)"
        rows={3}
        className="w-full rounded bg-slate-800 px-3 py-2 text-sm"
      />
      <div className="flex flex-wrap gap-1.5">
        {SUGGESTED_NOTES.map((suggestion) => (
          <button
            key={suggestion}
            onClick={() => setNotes(suggestion)}
            className="rounded-full border border-slate-700 px-2 py-0.5 text-[11px] text-slate-400 hover:border-sky-500 hover:text-slate-200"
          >
            {suggestion.length > 40 ? `${suggestion.slice(0, 40)}…` : suggestion}
          </button>
        ))}
      </div>
      <div className="flex gap-2">
        <button
          disabled={busy}
          onClick={() => submit("justified")}
          className="rounded bg-emerald-600 px-3 py-1.5 text-sm font-semibold hover:bg-emerald-500 disabled:opacity-40"
        >
          Justified
        </button>
        <button
          disabled={busy}
          onClick={() => submit("deviation_confirmed")}
          className="rounded bg-red-600 px-3 py-1.5 text-sm font-semibold hover:bg-red-500 disabled:opacity-40"
        >
          Deviation Confirmed
        </button>
      </div>
    </div>
  );
}
