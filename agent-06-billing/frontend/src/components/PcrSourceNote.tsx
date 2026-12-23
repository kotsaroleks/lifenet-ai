import type { Claim } from "../api/types";

export function PcrSourceNote({ claim }: { claim: Claim }) {
  const isLive = claim.pcr_source === "agent02_live";

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900/60 px-3 py-2 text-xs text-slate-400">
      {isLive ? (
        <>
          Sourced from <span className="text-slate-200">Agent 02</span> (live, cleared call{" "}
          <span className="font-mono">{claim.call_id}</span>).
        </>
      ) : (
        <>
          <span className="text-slate-200">Synthetic</span> PCR generated for this demo (
          <span className="font-mono">{claim.call_id}</span>).
        </>
      )}
    </div>
  );
}
