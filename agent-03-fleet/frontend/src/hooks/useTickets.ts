import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";
import type { Ticket } from "../api/types";

export function useTickets() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    const all = await api.listTickets();
    setTickets(all);
  }, []);

  useEffect(() => {
    refresh().finally(() => setLoading(false));
  }, [refresh]);

  const acknowledge = useCallback(
    async (ticketId: string) => {
      await api.acknowledgeTicket(ticketId);
      await refresh();
    },
    [refresh],
  );

  return { tickets, loading, refresh, acknowledge };
}
