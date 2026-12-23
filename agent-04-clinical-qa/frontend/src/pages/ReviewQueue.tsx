import { useState } from "react";
import { FlagRow } from "../components/FlagRow";
import { LoadDemoBatchButton } from "../components/LoadDemoBatchButton";
import { useFlags } from "../hooks/useFlags";
import type { Flag } from "../api/types";

type SortKey = "severity" | "date" | "status";

const SEVERITY_ORDER: Record<string, number> = { urgent_review: 0, review_recommended: 1 };

function sortFlags(flags: Flag[], key: SortKey): Flag[] {
  const sorted = [...flags];
  if (key === "severity") {
    sorted.sort((a, b) => SEVERITY_ORDER[a.severity] - SEVERITY_ORDER[b.severity]);
  } else if (key === "date") {
    sorted.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  } else {
    sorted.sort((a, b) => a.review_status.localeCompare(b.review_status));
  }
  return sorted;
}

export function ReviewQueue() {
  const { flags, loading, batchInfo, loadDemoBatch } = useFlags();
  const [sortKey, setSortKey] = useState<SortKey>("severity");
  const [statusFilter, setStatusFilter] = useState<string>("pending");

  const filtered = statusFilter === "all" ? flags : flags.filter((f) => f.review_status === statusFilter);
  const sorted = sortFlags(filtered, sortKey);

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">Review Queue</h1>
        <p className="text-sm text-slate-400">Flagged cases requiring physician review.</p>
      </div>

      <LoadDemoBatchButton onLoad={loadDemoBatch} batchInfo={batchInfo} />

      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400">
        <div className="flex items-center gap-2">
          <span>Sort:</span>
          {(["severity", "date", "status"] as SortKey[]).map((key) => (
            <button
              key={key}
              onClick={() => setSortKey(key)}
              className={`rounded px-2 py-1 ${sortKey === key ? "bg-slate-700 text-slate-100" : "hover:bg-slate-800"}`}
            >
              {key}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <span>Status:</span>
          {["pending", "justified", "deviation_confirmed", "all"].map((status) => (
            <button
              key={status}
              onClick={() => setStatusFilter(status)}
              className={`rounded px-2 py-1 ${statusFilter === status ? "bg-slate-700 text-slate-100" : "hover:bg-slate-800"}`}
            >
              {status.replace("_", " ")}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <p className="text-sm text-slate-500">Loading…</p>
      ) : sorted.length === 0 ? (
        <p className="text-sm text-slate-500">
          No flags{statusFilter !== "all" ? ` with status "${statusFilter}"` : ""} — load a demo batch to get started.
        </p>
      ) : (
        <div className="space-y-2">
          {sorted.map((flag) => (
            <FlagRow key={flag.flag_id} flag={flag} />
          ))}
        </div>
      )}
    </div>
  );
}
