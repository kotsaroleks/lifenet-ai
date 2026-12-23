import { useState } from "react";
import { api } from "../api/client";
import type { AttackCategory } from "../api/types";

const CATEGORIES: { label: string; value: AttackCategory }[] = [
  { label: "DoS", value: "dos" },
  { label: "Probe", value: "probe" },
  { label: "R2L", value: "r2l" },
  { label: "U2R", value: "u2r" },
];

export function InjectAttackControl() {
  const [busy, setBusy] = useState<AttackCategory | null>(null);

  async function inject(category: AttackCategory) {
    setBusy(category);
    try {
      await api.injectAttack(category);
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="mb-2 text-sm font-semibold text-slate-200">Inject Demo Attack</h2>
      <p className="mb-2 text-xs text-slate-500">
        Streams a real, pre-validated high-confidence NSL-KDD attack pattern for the next ~18 flows.
      </p>
      <div className="grid grid-cols-2 gap-2">
        {CATEGORIES.map((c) => (
          <button
            key={c.value}
            disabled={busy !== null}
            onClick={() => inject(c.value)}
            className="rounded bg-red-700 px-3 py-2 text-sm font-semibold hover:bg-red-600 disabled:opacity-40"
          >
            {busy === c.value ? "Injecting…" : c.label}
          </button>
        ))}
      </div>
    </div>
  );
}
