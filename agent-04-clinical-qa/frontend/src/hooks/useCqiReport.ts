import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import type { CqiReportResponse } from "../api/types";

export function useCqiReport(period: string) {
  const [report, setReport] = useState<CqiReportResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getCqiReport(period);
      setReport(data);
      setError(null);
    } catch {
      setError("No report available yet — load a demo batch first.");
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { report, loading, error, refresh };
}
