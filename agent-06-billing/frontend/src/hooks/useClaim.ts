import { useState } from "react";
import { api } from "../api/client";
import type { Claim } from "../api/types";

export function useClaim() {
  const [claim, setClaim] = useState<Claim | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadClaim(callId: string) {
    setLoading(true);
    setError(null);
    setClaim(null);
    try {
      const result = await api.createClaimFromCall(callId || "new");
      setClaim(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load claim");
    } finally {
      setLoading(false);
    }
  }

  async function approve() {
    if (!claim) return;
    const result = await api.reviewClaim(claim.claim_id, "approve");
    setClaim(result);
  }

  async function hold(notes: string) {
    if (!claim) return;
    const result = await api.reviewClaim(claim.claim_id, "hold", notes);
    setClaim(result);
  }

  return { claim, loading, error, loadClaim, approve, hold };
}
