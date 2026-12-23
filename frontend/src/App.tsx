import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { Disclaimer } from "./components/Disclaimer";
import { AmbulanceView } from "./pages/AmbulanceView";
import { EdDashboard } from "./pages/EdDashboard";

function Home() {
  return (
    <div className="mx-auto max-w-xl space-y-4 p-6 text-center">
      <h1 className="text-2xl font-semibold">Pre-Arrival Triage &amp; Handoff Agent</h1>
      <p className="text-sm text-slate-400">PoC demo — pick a screen.</p>
      <div className="flex justify-center gap-4">
        <Link to="/ambulance" className="rounded-lg bg-sky-600 px-4 py-2 font-medium hover:bg-sky-500">
          Ambulance View
        </Link>
        <Link to="/dashboard" className="rounded-lg bg-emerald-600 px-4 py-2 font-medium hover:bg-emerald-500">
          ED Dashboard
        </Link>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter basename="/agent-01">
      <div className="flex min-h-screen flex-col">
        <div className="flex-1">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/ambulance" element={<AmbulanceView />} />
            <Route path="/dashboard" element={<EdDashboard />} />
          </Routes>
        </div>
        <Disclaimer />
      </div>
    </BrowserRouter>
  );
}
