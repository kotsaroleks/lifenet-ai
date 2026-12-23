import { useState } from "react";

interface Props {
  onLoad: () => Promise<unknown>;
  batchInfo: { batchId: string; caseCount: number } | null;
}

export function LoadDemoBatchButton({ onLoad, batchInfo }: Props) {
  const [busy, setBusy] = useState(false);

  async function handleClick() {
    setBusy(true);
    try {
      await onLoad();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex items-center gap-3 rounded-lg border border-slate-800 bg-slate-900 px-4 py-3">
      <button
        onClick={handleClick}
        disabled={busy}
        className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold hover:bg-sky-500 disabled:opacity-40"
      >
        {busy ? "Generating…" : "Load Demo Batch"}
      </button>
      {batchInfo && (
        <span className="text-xs text-slate-400">
          Loaded {batchInfo.caseCount} cases (batch {batchInfo.batchId})
        </span>
      )}
    </div>
  );
}
