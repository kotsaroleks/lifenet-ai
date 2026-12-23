import type { Span } from "../api/types";

const LABEL_COLORS: Record<string, string> = {
  age: "bg-sky-500/30",
  sex: "bg-sky-500/30",
  chief_complaint: "bg-amber-500/30",
  medication_dose: "bg-emerald-500/30",
  medication_med_name: "bg-emerald-500/30",
  medication_route: "bg-emerald-500/30",
  medication_time: "bg-emerald-500/30",
  ecg_finding: "bg-purple-500/30",
  gcs: "bg-purple-500/30",
  spo2: "bg-purple-500/30",
  stroke_findings: "bg-purple-500/30",
  priority: "bg-rose-500/30",
  destination: "bg-rose-500/30",
  prenotify: "bg-rose-500/30",
};

interface Segment {
  text: string;
  label?: string;
}

function buildSegments(transcript: string, spans: Span[]): Segment[] {
  const sorted = [...spans].sort((a, b) => a.start - b.start);
  const segments: Segment[] = [];
  let cursor = 0;
  for (const span of sorted) {
    if (span.start < cursor) continue;
    if (span.start > cursor) segments.push({ text: transcript.slice(cursor, span.start) });
    segments.push({ text: transcript.slice(span.start, span.end), label: span.label });
    cursor = span.end;
  }
  if (cursor < transcript.length) segments.push({ text: transcript.slice(cursor) });
  return segments;
}

interface Props {
  transcript: string;
  spans: Span[];
}

export function TranscriptPane({ transcript, spans }: Props) {
  const segments = buildSegments(transcript, spans);

  return (
    <div className="rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="mb-2 text-sm font-semibold text-slate-300">Radio Transcript</h2>
      <p className="text-sm leading-relaxed text-slate-200">
        {segments.map((seg, i) =>
          seg.label ? (
            <mark
              key={i}
              className={`rounded px-0.5 ${LABEL_COLORS[seg.label] ?? "bg-slate-500/30"}`}
              title={seg.label}
            >
              {seg.text}
            </mark>
          ) : (
            <span key={i}>{seg.text}</span>
          ),
        )}
      </p>
      <div className="mt-3 flex flex-wrap gap-2 text-[10px] text-slate-500">
        <span className="rounded bg-sky-500/30 px-1.5 py-0.5">age/sex</span>
        <span className="rounded bg-amber-500/30 px-1.5 py-0.5">chief complaint</span>
        <span className="rounded bg-emerald-500/30 px-1.5 py-0.5">medication</span>
        <span className="rounded bg-purple-500/30 px-1.5 py-0.5">finding</span>
        <span className="rounded bg-rose-500/30 px-1.5 py-0.5">disposition</span>
      </div>
    </div>
  );
}
