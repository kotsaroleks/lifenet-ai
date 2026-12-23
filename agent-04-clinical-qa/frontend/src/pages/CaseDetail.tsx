import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import type { CaseScoringResponse, Flag } from "../api/types";
import { EvidenceCard } from "../components/EvidenceCard";
import { ReviewActionPanel } from "../components/ReviewActionPanel";

const STATUS_LABELS: Record<string, string> = { PASS: "Pass", FAIL: "Fail" };

export function CaseDetail() {
  const { flagId } = useParams<{ flagId: string }>();
  const [flag, setFlag] = useState<Flag | null>(null);
  const [scoring, setScoring] = useState<CaseScoringResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!flagId) return;
    const allFlags = await api.listFlags();
    const found = allFlags.find((f) => f.flag_id === flagId);
    if (!found) {
      setError("Flag not found");
      return;
    }
    setFlag(found);
    const scoringData = await api.getCaseScoring(found.case_id);
    setScoring(scoringData);
  }, [flagId]);

  useEffect(() => {
    load().catch((err: unknown) => setError(err instanceof Error ? err.message : "Failed to load the case"));
  }, [load]);

  async function handleReview(id: string, status: "justified" | "deviation_confirmed", notes: string) {
    await api.reviewFlag(id, status, notes);
    await load();
  }

  if (error) {
    return (
      <div className="mx-auto max-w-3xl p-6">
        <p className="text-red-400">{error}</p>
        <Link to="/" className="text-sky-400 underline">
          Back to Review Queue
        </Link>
      </div>
    );
  }

  if (!flag || !scoring) {
    return <div className="mx-auto max-w-3xl p-6 text-slate-500">Loading…</div>;
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6">
      <Link to="/" className="text-sm text-sky-400 underline">
        ← Back to Review Queue
      </Link>

      <div>
        <h1 className="text-xl font-semibold">Case {flag.case_id}</h1>
        <p className="text-sm text-slate-400">Batch {flag.batch_id}</p>
      </div>

      <EvidenceCard title={flag.measure_name} source={flag.measure_source} evidence={flag.evidence} />

      <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
        <h2 className="mb-2 text-sm font-semibold text-slate-200">All Measures for This Case</h2>
        <div className="space-y-1.5 text-sm">
          {scoring.measures.map((m) => (
            <div
              key={m.measure_id}
              className={`flex items-center justify-between rounded px-2 py-1 ${
                m.measure_id === flag.measure_id ? "bg-slate-800" : ""
              }`}
            >
              <span className="text-slate-300">{m.measure_name}</span>
              <span
                className={
                  !m.applicable
                    ? "text-slate-500"
                    : m.result === "PASS"
                      ? "text-emerald-400"
                      : "text-red-400"
                }
              >
                {m.applicable ? STATUS_LABELS[m.result ?? ""] : "N/A"}
              </span>
            </div>
          ))}
        </div>
      </div>

      <ReviewActionPanel flag={flag} onReview={handleReview} />
    </div>
  );
}
