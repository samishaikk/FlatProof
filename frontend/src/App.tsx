import { Link, Route, Routes } from "react-router";

import HealthBadge from "./components/HealthBadge";
import ComparePage from "./pages/ComparePage";
import FlatPage from "./pages/FlatPage";
import FlatsPage from "./pages/FlatsPage";
import LandlordDeductionsPage from "./pages/LandlordDeductionsPage";
import ReportPage from "./pages/ReportPage";
import SettlementPage from "./pages/SettlementPage";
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
          <Route path="/flats/:flatId/settlement" element={<SettlementPage />} />
          <Route path="/reports/:reportId" element={<ReportPage />} />
          <Route path="/sign/:token" element={<SignPage />} />
          <Route path="/sign/:token/deductions" element={<LandlordDeductionsPage />} />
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