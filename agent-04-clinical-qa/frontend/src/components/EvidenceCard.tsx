function formatKey(key: string): string {
  return key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number") return Number.isInteger(value) ? String(value) : value.toFixed(2);
  return String(value);
}

interface Props {
  title: string;
  source: string;
  evidence: Record<string, unknown>;
}

export function EvidenceCard({ title, source, evidence }: Props) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="text-sm font-semibold text-slate-200">{title}</h2>
      <p className="mb-3 text-xs text-slate-500">Source: {source}</p>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
        {Object.entries(evidence).map(([key, value]) => (
          <div key={key} className="contents">
            <dt className="text-slate-500">{formatKey(key)}</dt>
            <dd className="text-slate-200">{formatValue(value)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
