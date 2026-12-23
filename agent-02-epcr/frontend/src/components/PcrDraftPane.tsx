import type { NemsisElementMeta } from "../api/types";
import { NemsisFieldRow } from "./NemsisFieldRow";

interface Props {
  elements: Record<string, unknown>;
  meta: NemsisElementMeta[];
  onEditField: (elementId: string, value: unknown) => Promise<void>;
  readOnly: boolean;
}

const SECTION_ORDER = [
  "eScene",
  "eTimes",
  "eCrew",
  "ePatient",
  "eSituation",
  "eHistory",
  "eVitals",
  "eMedications",
  "eProcedures",
  "eDisposition",
];

export function PcrDraftPane({ elements, meta, onEditField, readOnly }: Props) {
  const bySection = new Map<string, NemsisElementMeta[]>();
  for (const m of meta) {
    if (!bySection.has(m.section)) bySection.set(m.section, []);
    bySection.get(m.section)!.push(m);
  }

  return (
    <div className="max-h-[70vh] space-y-4 overflow-y-auto rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="text-sm font-semibold text-slate-300">Structured PCR Draft</h2>
      {SECTION_ORDER.filter((s) => bySection.has(s)).map((section) => (
        <div key={section}>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">{section}</h3>
          <div className="divide-y divide-slate-800">
            {bySection.get(section)!.map((m) => (
              <NemsisFieldRow
                key={m.element_id}
                meta={m}
                value={elements[m.element_id]}
                onSave={(value) => onEditField(m.element_id, value)}
                readOnly={readOnly}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
