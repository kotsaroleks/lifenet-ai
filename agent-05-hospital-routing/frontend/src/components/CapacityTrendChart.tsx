import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CapacityHistoryPoint } from "../api/types";

interface Props {
  history: CapacityHistoryPoint[];
}

export function CapacityTrendChart({ history }: Props) {
  const data = history.map((p) => ({ tick_number: p.tick_number, ed_occupancy_pct: p.ed_occupancy_pct }));

  return (
    <div className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis
            dataKey="tick_number"
            stroke="#94a3b8"
            label={{ value: "Tick", position: "insideBottom", offset: -5, fill: "#94a3b8" }}
          />
          <YAxis
            stroke="#94a3b8"
            domain={[50, 100]}
            label={{ value: "ED occupancy %", angle: -90, position: "insideLeft", fill: "#94a3b8" }}
          />
          <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
          <ReferenceLine
            y={85}
            stroke="#ef4444"
            strokeDasharray="4 4"
            label={{ value: "near capacity", fill: "#ef4444", position: "insideTopRight" }}
          />
          <Line
            type="monotone"
            dataKey="ed_occupancy_pct"
            name="ED occupancy % (synthetic)"
            stroke="#38bdf8"
            dot={false}
            strokeWidth={2}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
