import { BrowserRouter, Link, NavLink, Route, Routes } from "react-router-dom";
import { Disclaimer } from "./components/Disclaimer";
import { TraineeSessionPage } from "./pages/TraineeSessionPage";
import { FeedbackReportPage } from "./pages/FeedbackReportPage";
import { TrainingOfficerDashboardPage } from "./pages/TrainingOfficerDashboardPage";

function NavBar() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `rounded px-3 py-1.5 text-sm font-medium ${
      isActive ? "bg-slate-800 text-slate-100" : "text-slate-400 hover:text-slate-200"
    }`;

  return (
    <nav className="flex items-center gap-2 border-b border-slate-800 bg-slate-950 px-6 py-3">
      <Link to="/" className="mr-4 font-semibold">
        Training &amp; Simulation Agent
      </Link>
      <NavLink to="/" end className={linkClass}>
        Trainee Session
      </NavLink>
      <NavLink to="/dashboard" className={linkClass}>
        Training Officer Dashboard
      </NavLink>
    </nav>
  );
}

export default function App() {
  return (
    <BrowserRouter basename="/agent-07">
      <div className="flex min-h-screen flex-col">
        <NavBar />
        <div className="flex-1">
          <Routes>
            <Route path="/" element={<TraineeSessionPage />} />
            <Route path="/feedback/:sessionId" element={<FeedbackReportPage />} />
            <Route path="/dashboard" element={<TrainingOfficerDashboardPage />} />
          </Routes>
        </div>
        <Disclaimer />
      </div>
    </BrowserRouter>
  );
}
