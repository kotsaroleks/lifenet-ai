import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { CapacityHistoryPoint } from "../api/types";

export function useCapacityHistory(facilityId: string | null, refreshKey: number) {
  const [history, setHistory] = useState<CapacityHistoryPoint[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!facilityId) {
      setHistory([]);
      return;
    }
    setLoading(true);
    api
      .getCapacityHistory(facilityId)
      .then(setHistory)
      .finally(() => setLoading(false));
  }, [facilityId, refreshKey]);

  return { history, loading };
}
