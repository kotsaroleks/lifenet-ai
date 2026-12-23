import { useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { StreamFrame, VitalsPayload } from "../api/types";

const RING_BUFFER_SECONDS = 4;
const SAMPLE_RATE_HZ = 500;
const RING_BUFFER_SIZE = RING_BUFFER_SECONDS * SAMPLE_RATE_HZ;

export interface EcgRingBuffer {
  samples: Float32Array;
  writeIndex: number;
  filled: boolean;
}

/** Returns the buffer's samples in chronological (oldest-first) order. */
export function readOrderedSamples(buffer: EcgRingBuffer): Float32Array {
  if (!buffer.filled) {
    return buffer.samples.slice(0, buffer.writeIndex);
  }
  const tail = buffer.samples.slice(buffer.writeIndex);
  const head = buffer.samples.slice(0, buffer.writeIndex);
  const ordered = new Float32Array(tail.length + head.length);
  ordered.set(tail, 0);
  ordered.set(head, tail.length);
  return ordered;
}

export function useRunStream(runId: string | null) {
  const [latestVitals, setLatestVitals] = useState<VitalsPayload | null>(null);
  const [connected, setConnected] = useState(false);
  const bufferRef = useRef<EcgRingBuffer>({
    samples: new Float32Array(RING_BUFFER_SIZE),
    writeIndex: 0,
    filled: false,
  });

  useEffect(() => {
    if (!runId) return undefined;

    bufferRef.current = {
      samples: new Float32Array(RING_BUFFER_SIZE),
      writeIndex: 0,
      filled: false,
    };
    setLatestVitals(null);

    const ws = new WebSocket(api.runStreamUrl(runId));
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onerror = () => setConnected(false);
    ws.onmessage = (event) => {
      const frame: StreamFrame = JSON.parse(event.data);
      setLatestVitals(frame.vitals);
      const buf = bufferRef.current;
      for (const value of frame.ecg_lead_ii_mv) {
        buf.samples[buf.writeIndex] = value;
        buf.writeIndex = (buf.writeIndex + 1) % buf.samples.length;
        if (buf.writeIndex === 0) buf.filled = true;
      }
    };

    return () => ws.close();
  }, [runId]);

  return { latestVitals, connected, ecgBufferRef: bufferRef };
}
