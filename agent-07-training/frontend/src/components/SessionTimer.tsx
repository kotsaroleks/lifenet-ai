import { useEffect, useState } from "react";

interface Props {
  startedAt: string;
  running: boolean;
}

// Purely cosmetic -- gives the session a "real call" feel per the spec's own
// framing ("a subtle timer...not a quiz"). Never sent to the backend or used
// in scoring.
export function SessionTimer({ startedAt, running }: Props) {
  const [elapsedS, setElapsedS] = useState(0);

  useEffect(() => {
    if (!running) return;
    const startMs = new Date(startedAt).getTime();
    const interval = setInterval(() => {
      setElapsedS(Math.max(0, Math.floor((Date.now() - startMs) / 1000)));
    }, 1000);
    return () => clearInterval(interval);
  }, [startedAt, running]);

  const mm = String(Math.floor(elapsedS / 60)).padStart(2, "0");
  const ss = String(elapsedS % 60).padStart(2, "0");

  return <span className="font-mono text-xs text-slate-500">{mm}:{ss}</span>;
}
