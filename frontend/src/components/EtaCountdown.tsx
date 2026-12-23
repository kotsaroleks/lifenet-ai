import { useEffect, useState } from "react";

interface Props {
  startedAt: string;
  etaMinutes: number;
}

export function EtaCountdown({ startedAt, etaMinutes }: Props) {
  const [remainingS, setRemainingS] = useState(etaMinutes * 60);

  useEffect(() => {
    const startMs = new Date(startedAt).getTime();
    const targetMs = startMs + etaMinutes * 60_000;
    const tick = () => setRemainingS(Math.max(0, Math.round((targetMs - Date.now()) / 1000)));
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [startedAt, etaMinutes]);

  const minutes = Math.floor(remainingS / 60);
  const seconds = remainingS % 60;

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-3">
      <div className="text-xs text-slate-400">ETA to receiving ED</div>
      <div className="text-2xl font-semibold tabular-nums">
        {minutes}:{seconds.toString().padStart(2, "0")}
      </div>
    </div>
  );
}
