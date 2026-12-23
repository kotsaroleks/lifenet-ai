import { useCallback, useState } from "react";
import { api, ClearBlockedError } from "../api/client";
import type { PcrDraftResponse, ScenarioTemplate } from "../api/types";

export function useCallDraft() {
  const [callId, setCallId] = useState<string | null>(null);
  const [draft, setDraft] = useState<PcrDraftResponse | null>(null);
  const [clearBlockedMissing, setClearBlockedMissing] = useState<string[] | null>(null);
  const [loading, setLoading] = useState(false);

  const startCall = useCallback(async (scenarioTemplate: ScenarioTemplate) => {
    setLoading(true);
    try {
      const started = await api.startCall({ scenario_template: scenarioTemplate });
      setCallId(started.call_id);
      setClearBlockedMissing(null);
      const freshDraft = await api.getDraft(started.call_id);
      setDraft(freshDraft);
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshDraft = useCallback(async (id: string) => {
    const freshDraft = await api.getDraft(id);
    setDraft(freshDraft);
  }, []);

  const editField = useCallback(
    async (elementId: string, value: unknown) => {
      if (!callId) return;
      const updated = await api.editField(callId, elementId, value);
      setDraft(updated);
      setClearBlockedMissing(null);
    },
    [callId],
  );

  const clearCall = useCallback(async () => {
    if (!callId) return;
    try {
      await api.clearCall(callId);
      setClearBlockedMissing(null);
      await refreshDraft(callId);
    } catch (err) {
      if (err instanceof ClearBlockedError) {
        setClearBlockedMissing(err.completeness.missing);
        return;
      }
      throw err;
    }
  }, [callId, refreshDraft]);

  return { callId, draft, loading, clearBlockedMissing, startCall, editField, clearCall };
}
