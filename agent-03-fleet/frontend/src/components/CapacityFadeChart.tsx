import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ProjectedPoint, TelemetryPoint } from "../api/types";

interface Row {
  cycle_number: number;
  observed?: number;
  projected?: number;
}

interface Props {
  history: TelemetryPoint[];
  projected: ProjectedPoint[];
  thresholdPct: number;
}

export function CapacityFadeChart({ history, projected, thresholdPct }: Props) {
  const rows = new Map<number, Row>();

  for (const p of history) {
    rows.set(p.cycle_number, { cycle_number: p.cycle_number, observed: p.capacity_pct_of_rated });
  }
  // The projected series' first point is always the device's current (last
  // observed) cycle -- merging it into the same row instead of a separate one
  // makes the dashed projection line visually connect to the solid one.
  for (const p of projected) {
    const existing = rows.get(p.cycle_number);
    if (existing) {
      existing.projected = p.capacity_pct_of_rated;
    } else {
      rows.set(p.cycle_number, { cycle_number: p.cycle_number, projected: p.capacity_pct_of_rated });
    }
  }

  const data = Array.from(rows.values()).sort((a, b) => a.cycle_number - b.cycle_number);

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis
            dataKey="cycle_number"
            stroke="#94a3b8"
            label={{ value: "Cycle", position: "insideBottom", offset: -5, fill: "#94a3b8" }}
          />
          <YAxis
            stroke="#94a3b8"
            domain={[50, 105]}
            label={{ value: "Capacity % of rated", angle: -90, position: "insideLeft", fill: "#94a3b8" }}
          />
          <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
          <Legend />
          <ReferenceLine
            y={thresholdPct}
            stroke="#ef4444"
            strokeDasharray="4 4"
            label={{ value: "70% replacement threshold", fill: "#ef4444", position: "insideTopRight" }}
          />
          <Line
            type="monotone"
            dataKey="observed"
            name="Observed (real NASA data)"
            stroke="#38bdf8"
            dot={false}
            strokeWidth={2}
            connectNulls={false}
          />
          <Line
            type="monotone"
            dataKey="projected"
            name="Projected trend"
            stroke="#f59e0b"
            strokeDasharray="5 5"
            dot={false}
            strokeWidth={2}
            connectNulls={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
