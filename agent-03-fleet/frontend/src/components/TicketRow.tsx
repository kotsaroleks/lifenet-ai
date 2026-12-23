import { useState } from "react";
import type { Ticket } from "../api/types";

const REASON_LABELS: Record<string, string> = {
  battery_rul_risk: "Battery RUL Risk",
  self_test_failure: "Self-Test Failure",
  firmware_noncompliance: "Firmware Non-Compliance",
};

interface Props {
  ticket: Ticket;
  onAcknowledge: (ticketId: string) => Promise<void>;
}

export function TicketRow({ ticket, onAcknowledge }: Props) {
  const [busy, setBusy] = useState(false);

  async function handleAck() {
    setBusy(true);
    try {
      await onAcknowledge(ticket.ticket_id);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-red-600 px-2 py-0.5 text-xs font-semibold text-white">
            {REASON_LABELS[ticket.reason] ?? ticket.reason}
          </span>
          <span className="text-xs text-slate-400">device {ticket.device_id}</span>
        </div>
        <span className="text-xs text-slate-500">risk {(ticket.risk_score * 100).toFixed(0)}%</span>
      </div>
      <p className="mt-2 text-sm text-slate-300">{ticket.detail}</p>
      <p className="mt-1 text-sm font-medium text-slate-100">{ticket.recommended_action}</p>

      {ticket.status === "acknowledged" ? (
        <div className="mt-3 text-sm font-semibold text-emerald-400">
          Acknowledged {ticket.acknowledged_at && new Date(ticket.acknowledged_at).toLocaleTimeString()}
        </div>
      ) : (
        <button
          disabled={busy}
          onClick={handleAck}
          className="mt-3 rounded bg-emerald-600 px-3 py-1.5 text-sm font-semibold hover:bg-emerald-500 disabled:opacity-40"
        >
          Acknowledge
        </button>
      )}
    </div>
  );
}
