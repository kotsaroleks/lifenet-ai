import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import type { Hospital } from "../api/types";

export function useHospitalNetwork() {
  const [hospitals, setHospitals] = useState<Hospital[]>([]);
  const [tickNumber, setTickNumber] = useState(0);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    const data = await api.getHospitals();
    setHospitals(data);
  }, []);

  useEffect(() => {
    setLoading(true);
    refresh().finally(() => setLoading(false));
  }, [refresh]);

  async function tick() {
    const result = await api.tick();
    setTickNumber(result.tick_number);
    await refresh();
  }

  return { hospitals, tickNumber, loading, tick, refresh };
}
