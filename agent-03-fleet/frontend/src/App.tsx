import { BrowserRouter, Link, NavLink, Route, Routes } from "react-router-dom";
import { Disclaimer } from "./components/Disclaimer";
import { DeviceDetail } from "./pages/DeviceDetail";
import { FleetGrid } from "./pages/FleetGrid";
import { ServiceQueue } from "./pages/ServiceQueue";

function NavBar() {
  const linkClass = ({ isActive }: { isActive: boolean }) =>
    `rounded px-3 py-1.5 text-sm font-medium ${isActive ? "bg-slate-800 text-slate-100" : "text-slate-400 hover:text-slate-200"}`;

  return (
    <nav className="flex items-center gap-2 border-b border-slate-800 bg-slate-950 px-6 py-3">
      <Link to="/" className="mr-4 font-semibold">
        Fleet Readiness Agent
      </Link>
      <NavLink to="/" end className={linkClass}>
        Fleet Grid
      </NavLink>
      <NavLink to="/tickets" className={linkClass}>
        Service Queue
      </NavLink>
    </nav>
  );
}

export default function App() {
  return (
    <BrowserRouter basename="/agent-03">
      <div className="flex min-h-screen flex-col">
        <NavBar />
        <div className="flex-1">
          <Routes>
            <Route path="/" element={<FleetGrid />} />
            <Route path="/device/:deviceId" element={<DeviceDetail />} />
            <Route path="/tickets" element={<ServiceQueue />} />
          </Routes>
        </div>
        <Disclaimer />
      </div>
    </BrowserRouter>
  );
}
