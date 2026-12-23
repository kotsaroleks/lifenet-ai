import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { FlowMessage } from "../api/types";

export function FlowVolumeChart({ flows }: { flows: FlowMessage[] }) {
  const data = flows.map((f, i) => ({ index: i, bytes: f.bytes_sent + f.bytes_received }));

  return (
    <div className="h-48 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis dataKey="index" stroke="#94a3b8" tick={false} />
          <YAxis stroke="#94a3b8" label={{ value: "bytes/flow", angle: -90, position: "insideLeft", fill: "#94a3b8" }} />
          <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
          <Line type="monotone" dataKey="bytes" stroke="#38bdf8" dot={false} isAnimationActive={false} strokeWidth={1.5} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
