import { Link, Route, Routes } from "react-router";

import HealthBadge from "./components/HealthBadge";
import RequireLogin from "./components/RequireLogin";
import UserMenu from "./components/UserMenu";
import ComparePage from "./pages/ComparePage";
import FlatPage from "./pages/FlatPage";
import FlatsPage from "./pages/FlatsPage";
import LandlordDeductionsPage from "./pages/LandlordDeductionsPage";
import LoginPage from "./pages/LoginPage";
import ReportPage from "./pages/ReportPage";
import SettlementPage from "./pages/SettlementPage";
import SignPage from "./pages/SignPage";
import SignupPage from "./pages/SignupPage";
import VerifyEmailPage from "./pages/VerifyEmailPage";

export default function App() {
  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          FlatProof
        </Link>
        <div className="row">
          <UserMenu />
          <HealthBadge />
        </div>
      </header>

      <main className="container">
        <Routes>
          {/* open to everyone */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/verify-email" element={<VerifyEmailPage />} />
          <Route path="/sign/:token" element={<SignPage />} />
          <Route path="/sign/:token/deductions" element={<LandlordDeductionsPage />} />

          {/* tenant pages: need a login */}
          <Route path="/" element={<RequireLogin><FlatsPage /></RequireLogin>} />
          <Route path="/flats/:flatId" element={<RequireLogin><FlatPage /></RequireLogin>} />
          <Route path="/flats/:flatId/compare" element={<RequireLogin><ComparePage /></RequireLogin>} />
          <Route path="/flats/:flatId/settlement" element={<RequireLogin><SettlementPage /></RequireLogin>} />
          <Route path="/reports/:reportId" element={<RequireLogin><ReportPage /></RequireLogin>} />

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