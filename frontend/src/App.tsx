import { Link, Route, Routes } from "react-router";

import { useAuth } from "./auth-context";
import HealthBadge from "./components/HealthBadge";
import RequireLogin from "./components/RequireLogin";
import UserMenu from "./components/UserMenu";
import ComparePage from "./pages/ComparePage";
import FlatPage from "./pages/FlatPage";
import FlatsPage from "./pages/FlatsPage";
import HomePage from "./pages/HomePage";
import LandlordDeductionsPage from "./pages/LandlordDeductionsPage";
import LoginPage from "./pages/LoginPage";
import ReportPage from "./pages/ReportPage";
import SettlementPage from "./pages/SettlementPage";
import SignPage from "./pages/SignPage";
import SignupPage from "./pages/SignupPage";
import VerifyEmailPage from "./pages/VerifyEmailPage";

function Home() {
  const { user, loading } = useAuth();
  if (loading) return <p className="muted">Loading…</p>;
  return user ? <FlatsPage /> : <HomePage />;
}

export default function App() {
  const { user, loading } = useAuth();

  return (
    <>
      <header className="topbar">
        <Link to="/" className="brand">
          <span className="brand-mark">FP</span>
          FlatProof
        </Link>
        {user && <UserMenu />}
        {!user && !loading && (
          <nav className="row">
            <Link to="/login">Log in</Link>
            <Link className="button" to="/signup">
              Sign up
            </Link>
          </nav>
        )}
      </header>

      <main className="container">
        <Routes>
          {/* open to everyone */}
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/signup" element={<SignupPage />} />
          <Route path="/verify-email" element={<VerifyEmailPage />} />
          <Route path="/sign/:token" element={<SignPage />} />
          <Route path="/sign/:token/deductions" element={<LandlordDeductionsPage />} />

          {/* tenant pages: need a login */}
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

      <footer className="footer">
        <span>FlatProof · photo evidence for your rental deposit</span>
        <HealthBadge />
      </footer>
    </>
  );
}