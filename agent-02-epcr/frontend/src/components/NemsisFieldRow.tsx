import { useState } from "react";
import type { NemsisElementMeta } from "../api/types";

interface Props {
  meta: NemsisElementMeta;
  value: unknown;
  onSave: (value: unknown) => Promise<void>;
  readOnly: boolean;
}

function isEmpty(value: unknown): boolean {
  return value === null || value === undefined || value === "" || (Array.isArray(value) && value.length === 0);
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined) return "";
  if (Array.isArray(value)) return value.join(", ");
  return String(value);
}

export function NemsisFieldRow({ meta, value, onSave, readOnly }: Props) {
  const [editing, setEditing] = useState(false);
  const [draftValue, setDraftValue] = useState(displayValue(value));
  const [saving, setSaving] = useState(false);

  const empty = isEmpty(value);
  const gapHighlight = meta.required && empty;

  async function save() {
    setSaving(true);
    try {
      const nextValue =
        meta.datatype === "list"
          ? draftValue.split(",").map((s) => s.trim()).filter(Boolean)
          : draftValue;
      await onSave(nextValue);
    } finally {
      setSaving(false);
      setEditing(false);
    }
  }

  return (
    <div
      className={`flex items-center justify-between gap-2 rounded px-2 py-1.5 text-sm ${
        gapHighlight ? "bg-amber-500/10" : ""
      }`}
    >
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-1.5">
          <span className="text-slate-300">{meta.label}</span>
          {meta.required && <span className="text-[10px] text-amber-400">required</span>}
        </div>
        {editing ? (
          <input
            autoFocus
            className="mt-1 w-full rounded bg-slate-800 px-2 py-1 text-xs"
            value={draftValue}
            onChange={(e) => setDraftValue(e.target.value)}
            onBlur={save}
            onKeyDown={(e) => e.key === "Enter" && save()}
          />
        ) : (
          <button
            disabled={readOnly}
            onClick={() => {
              setDraftValue(displayValue(value));
              setEditing(true);
            }}
            className={`mt-0.5 block truncate text-left text-xs ${empty ? "italic text-amber-400" : "text-slate-400"}`}
          >
            {empty ? (readOnly ? "(not documented)" : "(not documented — click to fill in)") : displayValue(value)}
          </button>
        )}
      </div>
      {saving && <span className="text-[10px] text-slate-500">saving…</span>}
    </div>
  );
}
