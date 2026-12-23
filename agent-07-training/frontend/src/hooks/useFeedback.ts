import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { Feedback } from "../api/types";

export function useFeedback(sessionId: string | undefined) {
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) return;
    setLoading(true);
    setError(null);
    api
      .getFeedback(sessionId)
      .then(setFeedback)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load feedback"))
      .finally(() => setLoading(false));
  }, [sessionId]);

  return { feedback, loading, error };
}
