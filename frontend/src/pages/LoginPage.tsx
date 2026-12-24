import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router";

import { api, ApiError } from "../api";
import { useAuth } from "../auth-context";

export default function LoginPage() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const goTo = (location.state as { from?: string } | null)?.from ?? "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notVerified, setNotVerified] = useState(false);
  const [info, setInfo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function login() {
    setBusy(true);
    setError(null);
    setInfo(null);
    setNotVerified(false);
    try {
      setUser(await api.login(email, password));
      navigate(goTo, { replace: true });
    } catch (e) {
      setError((e as Error).message);
      setNotVerified(e instanceof ApiError && e.status === 403);
    } finally {
      setBusy(false);
    }
  }

  async function resend() {
    const result = await api.resendVerification(email);
    setInfo(result.detail);
  }

  return (
    <form
      className="card stack auth-card"
      onSubmit={(e) => {
        e.preventDefault();
        void login();
      }}
    >
      <h1>Log in</h1>
      <p className="muted">Welcome back. Log in to see your flats and reports.</p>
      <label>
        Email
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required />
      </label>
      <label>
        Password
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          required
        />
      </label>
      {error && <p className="error">{error}</p>}
      {notVerified && (
        <div>
          <button type="button" className="secondary" onClick={() => void resend()}>
            Send the verification link again
          </button>
        </div>
      )}
      {info && <p className="ok">{info}</p>}
      <button type="submit" className="block" disabled={busy}>
        {busy ? "Logging in…" : "Log in"}
      </button>
      <p className="muted">
        New here? <Link to="/signup">Create an account</Link>
      </p>
    </form>
  );
}