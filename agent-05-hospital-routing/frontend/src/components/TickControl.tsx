import { useState } from "react";

interface Props {
  tickNumber: number;
  onTick: () => Promise<unknown>;
}

export function TickControl({ tickNumber, onTick }: Props) {
  const [busy, setBusy] = useState(false);

  async function handleClick() {
    setBusy(true);
    try {
      await onTick();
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
        {busy ? "Advancing…" : "Advance Capacity Tick"}
      </button>
      <span className="text-sm text-slate-400">
        Tick <span className="text-slate-200">#{tickNumber}</span>
      </span>
    </div>
  );
}
