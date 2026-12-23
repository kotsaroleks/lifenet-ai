import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { FlowMessage } from "../api/types";

// Must match `threshold` in the backend's app/data/anomaly_classifier_meta.json.
const ANOMALY_SCORE_THRESHOLD = 0.15826437428707005;

export function AnomalyScoreChart({ flows }: { flows: FlowMessage[] }) {
  const data = flows.map((f, i) => ({ index: i, score: f.anomaly_score }));

  return (
    <div className="h-48 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="index" stroke="#94a3b8" tick={false} />
          <YAxis stroke="#94a3b8" domain={[0, 1]} />
          <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
          <ReferenceLine
            y={ANOMALY_SCORE_THRESHOLD}
            stroke="#ef4444"
            strokeDasharray="4 4"
            label={{ value: "escalation threshold", fill: "#ef4444", fontSize: 10, position: "insideTopLeft" }}
          />
          <Line type="monotone" dataKey="score" stroke="#f59e0b" dot={false} isAnimationActive={false} strokeWidth={1.5} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
