import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import type { CohortSummary } from "../api/types";

export function useCohortSummary(cohortId: string) {
  const [summary, setSummary] = useState<CohortSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.getCohortSummary(cohortId);
      setSummary(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load cohort summary");
    } finally {
      setLoading(false);
    }
  }, [cohortId]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { summary, loading, error, refresh };
}
