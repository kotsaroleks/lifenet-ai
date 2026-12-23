import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import type { DeviceSummary, TickResult } from "../api/types";

export function useFleet() {
  const [devices, setDevices] = useState<DeviceSummary[]>([]);
  const [tickNumber, setTickNumber] = useState(0);
  const [loading, setLoading] = useState(true);
  const [lastTick, setLastTick] = useState<TickResult | null>(null);

  const refresh = useCallback(async () => {
    const fleet = await api.listFleet();
    setDevices(fleet);
  }, []);

  useEffect(() => {
    refresh().finally(() => setLoading(false));
  }, [refresh]);

  const tick = useCallback(async () => {
    const result = await api.tick();
    setTickNumber(result.tick_number);
    setLastTick(result);
    await refresh();
    return result;
  }, [refresh]);

  return { devices, tickNumber, loading, lastTick, tick, refresh };
}
