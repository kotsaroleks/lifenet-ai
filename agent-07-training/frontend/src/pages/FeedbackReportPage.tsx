import { Link, useParams } from "react-router-dom";
import { useFeedback } from "../hooks/useFeedback";
import { FeedbackItem } from "../components/FeedbackItem";

export function FeedbackReportPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const { feedback, loading, error } = useFeedback(sessionId);

  if (loading) {
    return <div className="mx-auto max-w-2xl p-6 text-slate-500">Loading feedback…</div>;
  }
  if (error || !feedback) {
    return (
      <div className="mx-auto max-w-2xl space-y-3 p-6">
        <p className="text-sm text-red-400">{error ?? "No feedback available."}</p>
        <Link to="/" className="text-sm text-sky-400 underline">
          ← Back to Trainee Session
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6 p-6">
      <Link to="/" className="text-sm text-sky-400 underline">
        ← Back to Trainee Session
      </Link>
      <div>
        <h1 className="text-xl font-semibold">Feedback Report</h1>
        <p className="text-sm text-slate-400">
          Score: <span className="text-slate-200">{feedback.score_pct.toFixed(0)}%</span>
        </p>
        {feedback.weakest_competency_area && (
          <p className="text-xs text-slate-500">
            Weakest competency area (across all your sessions): {feedback.weakest_competency_area}
          </p>
        )}
      </div>
      <div className="space-y-3">
        {feedback.feedback.map((item) => (
          <FeedbackItem key={item.decision_point} item={item} />
        ))}
      </div>
    </div>
  );
}
