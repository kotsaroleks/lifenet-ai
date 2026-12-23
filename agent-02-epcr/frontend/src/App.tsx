import { Disclaimer } from "./components/Disclaimer";
import { CrewReview } from "./pages/CrewReview";

export default function App() {
  return (
    <div className="flex min-h-screen flex-col">
      <div className="flex-1">
        <CrewReview />
      </div>
      <Disclaimer />
    </div>
  );
}
