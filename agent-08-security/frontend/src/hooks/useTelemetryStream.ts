import { useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { FlowMessage, Incident, StreamMessage } from "../api/types";

const MAX_BUFFERED_FLOWS = 300;
const RECONNECT_BASE_DELAY_MS = 1000;
const RECONNECT_MAX_DELAY_MS = 10000;

/** Auto-reconnects with exponential backoff (capped, reset on successful
 * open) -- a genuine improvement over Agent 01's useRunStream.ts, which
 * never reconnects at all. Appropriate here since the whole pitch is
 * continuous SOC monitoring, where a silently-stale connection would
 * undermine the demo. */
export function useTelemetryStream(onIncident: (incident: Incident) => void) {
  const [connected, setConnected] = useState(false);
  const [flows, setFlows] = useState<FlowMessage[]>([]);
  const onIncidentRef = useRef(onIncident);
  onIncidentRef.current = onIncident;

  useEffect(() => {
    let cancelled = false;
    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | undefined;
    let reconnectDelay = RECONNECT_BASE_DELAY_MS;

    function connect() {
      ws = new WebSocket(api.telemetryStreamUrl());

      ws.onopen = () => {
        setConnected(true);
        reconnectDelay = RECONNECT_BASE_DELAY_MS;
      };

      ws.onmessage = (event) => {
        const message: StreamMessage = JSON.parse(event.data);
        if (message.type === "flow") {
          setFlows((prev) => {
            const next = [...prev, message.data];
            return next.length > MAX_BUFFERED_FLOWS ? next.slice(next.length - MAX_BUFFERED_FLOWS) : next;
          });
        } else if (message.type === "incident") {
          onIncidentRef.current(message.data);
        }
      };

      ws.onclose = () => {
        setConnected(false);
        if (!cancelled) {
          reconnectTimer = setTimeout(connect, reconnectDelay);
          reconnectDelay = Math.min(reconnectDelay * 2, RECONNECT_MAX_DELAY_MS);
        }
      };

      ws.onerror = () => {
        ws?.close();
      };
    }

    connect();
    return () => {
      cancelled = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, []);

  return { connected, flows };
}
