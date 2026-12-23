import { useState } from "react";
import { api } from "../api/client";
import type { Session } from "../api/types";

export function useSession() {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start(scenarioId: string, traineeId: string) {
    setLoading(true);
    setError(null);
    try {
      const result = await api.startSession(scenarioId, traineeId);
      setSession(result);
      return result;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start session");
      return null;
    } finally {
      setLoading(false);
    }
  }

  async function decide(decisionPoint: string, choice: string) {
    if (!session) return null;
    setLoading(true);
    setError(null);
    try {
      const result = await api.decide(session.session_id, decisionPoint, choice);
      setSession(result);
      return result;
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit decision");
      return null;
    } finally {
      setLoading(false);
    }
  }

  return { session, loading, error, start, decide };
}
