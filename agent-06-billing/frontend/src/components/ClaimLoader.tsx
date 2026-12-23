import { useState } from "react";

interface Props {
  loading: boolean;
  onSubmit: (callId: string) => void;
}

export function ClaimLoader({ loading, onSubmit }: Props) {
  const [callId, setCallId] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    onSubmit(callId.trim());
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3 rounded-lg border border-slate-800 bg-slate-900 p-4">
      <h2 className="text-sm font-semibold text-slate-200">Load Closed Call</h2>
      <label className="block text-xs text-slate-400">
        Agent 02 call_id (optional)
        <input
          type="text"
          value={callId}
          onChange={(e) => setCallId(e.target.value)}
          placeholder="leave blank to generate a synthetic call"
          className="mt-1 w-full rounded bg-slate-800 px-2 py-1.5 text-sm text-slate-100 placeholder:text-slate-500"
        />
      </label>
      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-lg bg-sky-600 px-4 py-2 text-sm font-semibold hover:bg-sky-500 disabled:opacity-40"
      >
        {loading ? "Extracting claim…" : "Load / Extract Claim"}
      </button>
    </form>
  );
}
