import { Link, Route, Routes } from "react-router";

import HealthBadge from "./components/HealthBadge";
import ComparePage from "./pages/ComparePage";
import FlatPage from "./pages/FlatPage";
import FlatsPage from "./pages/FlatsPage";
import ReportPage from "./pages/ReportPage";
import SignPage from "./pages/SignPage";

export default function App() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          FlatProof
        </Link>
        <HealthBadge />
      </header>

      <main className="container">
        <Routes>
          <Route path="/" element={<FlatsPage />} />
          <Route path="/flats/:flatId" element={<FlatPage />} />
          <Route path="/flats/:flatId/compare" element={<ComparePage />} />
          <Route path="/reports/:reportId" element={<ReportPage />} />
          <Route path="/sign/:token" element={<SignPage />} />
          <Route
            path="*"
            element={
              <p>
                Page not found. <Link to="/">Go home</Link>
              </p>
            }
          />
        </Routes>
      </main>
    </>
  );
}