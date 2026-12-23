import { BrowserRouter, Link, NavLink, Route, Routes } from "react-router-dom";
import { Disclaimer } from "./components/Disclaimer";
import { CaseDetail } from "./pages/CaseDetail";
import { CqiReport } from "./pages/CqiReport";
import { ReviewQueue } from "./pages/ReviewQueue";

function NavBar() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `rounded px-3 py-1.5 text-sm font-medium ${
      isActive ? "bg-slate-800 text-slate-100" : "text-slate-400 hover:text-slate-200"
    }`;

  return (
    <nav className="flex items-center gap-2 border-b border-slate-800 bg-slate-950 px-6 py-3">
      <Link to="/" className="mr-4 font-semibold">
        Clinical QA &amp; Compliance Agent
      </Link>
      <NavLink to="/" end className={linkClass}>
        Review Queue
      </NavLink>
      <NavLink to="/cqi-report" className={linkClass}>
        CQI Report
      </NavLink>
    </nav>
  );
}

export default function App() {
  return (
    <BrowserRouter basename="/agent-04">
      <div className="flex min-h-screen flex-col">
        <NavBar />
        <div className="flex-1">
          <Routes>
            <Route path="/" element={<ReviewQueue />} />
            <Route path="/flags/:flagId" element={<CaseDetail />} />
            <Route path="/cqi-report" element={<CqiReport />} />
          </Routes>
        </div>
        <Disclaimer />
      </div>
    </BrowserRouter>
  );
}
