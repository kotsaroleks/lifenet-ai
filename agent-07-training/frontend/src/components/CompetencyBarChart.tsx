import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { CompetencyAverage } from "../api/types";

export function CompetencyBarChart({ data }: { data: CompetencyAverage[] }) {
  if (data.length === 0) {
    return <p className="text-sm text-slate-500">No session data yet.</p>;
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 40 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
          <XAxis
            dataKey="competency_area"
            stroke="#94a3b8"
            angle={-20}
            textAnchor="end"
            interval={0}
            height={60}
            tick={{ fontSize: 11 }}
          />
          <YAxis stroke="#94a3b8" domain={[0, 100]} label={{ value: "Avg score %", angle: -90, position: "insideLeft", fill: "#94a3b8" }} />
          <Tooltip contentStyle={{ backgroundColor: "#0f172a", border: "1px solid #334155" }} />
          <Bar dataKey="average_score_pct" fill="#38bdf8" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
