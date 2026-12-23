import { useEffect, useState } from "react";

/** Shows a failed request that no component handled itself (a button click or a
 * page load), which would otherwise only reach the browser console. */
export function ErrorBanner() {
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    const show = (event: PromiseRejectionEvent) => {
      const reason: unknown = event.reason;
      setMessage(reason instanceof Error ? reason.message : String(reason));
    };
    window.addEventListener("unhandledrejection", show);
    return () => window.removeEventListener("unhandledrejection", show);
  }, []);

  if (!message) return null;

  return (
    <div
      role="alert"
      className="fixed inset-x-4 bottom-4 z-[2000] mx-auto flex max-w-xl items-start gap-3 rounded-lg border border-red-500 bg-slate-900 p-3 text-sm text-red-300 shadow-lg"
    >
      <span className="min-w-0 flex-1 break-words">Request failed: {message}</span>
      <button onClick={() => setMessage(null)} className="font-semibold text-slate-300 hover:text-slate-100">
        Dismiss
      </button>
    </div>
  );
}
