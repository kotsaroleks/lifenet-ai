import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import type { Flag } from "../api/types";

export function useFlags() {
  const [flags, setFlags] = useState<Flag[]>([]);
  const [loading, setLoading] = useState(true);
  const [batchInfo, setBatchInfo] = useState<{ batchId: string; caseCount: number } | null>(null);

  const refresh = useCallback(async () => {
    const all = await api.listFlags();
    setFlags(all);
  }, []);

  useEffect(() => {
    refresh().finally(() => setLoading(false));
  }, [refresh]);

  const loadDemoBatch = useCallback(async () => {
    setLoading(true);
    try {
      const result = await api.generateBatch(200);
      setBatchInfo({ batchId: result.batch_id, caseCount: result.case_count });
      await refresh();
    } finally {
      setLoading(false);
    }
  }, [refresh]);

  const reviewFlag = useCallback(
    async (flagId: string, status: "justified" | "deviation_confirmed", notes: string) => {
      await api.reviewFlag(flagId, status, notes);
      await refresh();
    },
    [refresh],
  );

  return { flags, loading, batchInfo, loadDemoBatch, reviewFlag, refresh };
}
