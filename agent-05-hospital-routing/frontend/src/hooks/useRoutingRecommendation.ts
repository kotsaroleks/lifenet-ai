import { useState } from "react";
import { api } from "../api/client";
import type { RecommendResponse, SuspectedCondition } from "../api/types";

export function useRoutingRecommendation() {
  const [result, setResult] = useState<RecommendResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(location: { lat: number; lon: number }, suspectedCondition: SuspectedCondition) {
    setLoading(true);
    setError(null);
    try {
      const data = await api.recommend(location, suspectedCondition);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Recommendation request failed");
    } finally {
      setLoading(false);
    }
  }

  return { result, loading, error, submit };
}
