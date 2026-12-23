import { useState } from "react";
import { api } from "../api/client";
import type { CaseTypeRequest, Scenario } from "../api/types";

export function useScenario() {
  const [scenario, setScenario] = useState<Scenario | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function generate(caseType: CaseTypeRequest, traineeId?: string) {
    setLoading(true);
    setError(null);
    try {
      const result = await api.generateScenario(caseType, traineeId);
      setScenario(result);
      return result;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate scenario");
      return null;
    } finally {
      setLoading(false);
    }
  }

  return { scenario, loading, error, generate };
}
