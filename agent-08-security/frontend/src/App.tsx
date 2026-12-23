import { Disclaimer } from "./components/Disclaimer";
import { SocDashboard } from "./pages/SocDashboard";

export default function App() {
  return (
    <div className="flex min-h-screen flex-col">
      <nav className="flex items-center gap-2 border-b border-slate-800 bg-slate-950 px-6 py-3">
        <span className="font-semibold">Security &amp; Anomaly Watch Agent</span>
      </nav>
      <div className="flex-1">
        <SocDashboard />
      </div>
      <Disclaimer />
    </div>
  );
}
