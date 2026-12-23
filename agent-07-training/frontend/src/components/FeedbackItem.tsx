import type { FeedbackItem as FeedbackItemType } from "../api/types";

export function FeedbackItem({ item }: { item: FeedbackItemType }) {
  const wasCorrect = item.trainee_choice === item.recommended_choice;

  return (
    <div className={`rounded-lg border p-4 text-sm ${wasCorrect ? "border-emerald-800 bg-emerald-950/20" : "border-amber-700 bg-amber-950/20"}`}>
      <div className="flex items-center justify-between">
        <span className="font-semibold text-slate-200">{item.decision_point}</span>
        <span className={wasCorrect ? "text-emerald-400" : "text-amber-400"}>{wasCorrect ? "Correct" : "Review"}</span>
      </div>
      <div className="mt-2 space-y-1 text-slate-300">
        <div>
          Your choice: <span className={wasCorrect ? "text-emerald-300" : "text-amber-300"}>{item.trainee_choice}</span>
        </div>
        {!wasCorrect && (
          <div>
            Recommended: <span className="text-emerald-300">{item.recommended_choice}</span>
          </div>
        )}
      </div>
      <p className="mt-2 text-xs text-slate-400">{item.note}</p>
      <p className="mt-1 text-[11px] italic text-slate-500">{item.citation}</p>
    </div>
  );
}
