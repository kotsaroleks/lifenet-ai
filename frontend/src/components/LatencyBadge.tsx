import { useEffect, useState } from "react";
import { api } from "../api/client";

interface Props {
  runId: string;
  generatedAt: string;
}

export function LatencyBadge({ runId, generatedAt }: Props) {
  const [latencyS, setLatencyS] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    api
      .getRun(runId)
      .then((run) => {
        if (cancelled || !run) return;
        const startedMs = new Date(run.started_at).getTime();
        const generatedMs = new Date(generatedAt).getTime();
        setLatencyS((generatedMs - startedMs) / 1000);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [runId, generatedAt]);

  if (latencyS === null) return null;

  const isFast = latencyS < 5;
  return (
    <span
      className={`rounded-full border px-2 py-0.5 text-[11px] ${
        isFast ? "border-emerald-700 text-emerald-400" : "border-amber-700 text-amber-400"
      }`}
    >
      Alert drafted in {latencyS.toFixed(1)}s
    </span>
  );
}
