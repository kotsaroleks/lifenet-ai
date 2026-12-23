import { TicketRow } from "../components/TicketRow";
import { useTickets } from "../hooks/useTickets";

export function ServiceQueue() {
  const { tickets, loading, acknowledge } = useTickets();
  const openTickets = tickets.filter((t) => t.status === "open");
  const acknowledgedTickets = tickets.filter((t) => t.status === "acknowledged");

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">Service Queue</h1>
        <p className="text-sm text-slate-400">Auto-generated service tickets from fleet risk scoring.</p>
      </div>

      {loading ? (
        <p className="text-sm text-slate-500">Loading tickets…</p>
      ) : (
        <>
          <div className="space-y-3">
            <h2 className="text-sm font-semibold text-slate-400">Open ({openTickets.length})</h2>
            {openTickets.length === 0 ? (
              <p className="text-sm text-slate-500">No open tickets yet — advance the fleet tick a few times.</p>
            ) : (
              openTickets.map((ticket) => (
                <TicketRow key={ticket.ticket_id} ticket={ticket} onAcknowledge={acknowledge} />
              ))
            )}
          </div>

          {acknowledgedTickets.length > 0 && (
            <div className="space-y-3">
              <h2 className="text-sm font-semibold text-slate-400">Acknowledged ({acknowledgedTickets.length})</h2>
              {acknowledgedTickets.map((ticket) => (
                <TicketRow key={ticket.ticket_id} ticket={ticket} onAcknowledge={acknowledge} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}
