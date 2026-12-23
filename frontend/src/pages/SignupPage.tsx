import { useState } from "react";
import { Link } from "react-router";

import { api } from "../api";

export default function SignupPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [sentTo, setSentTo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function signup() {
    setBusy(true);
    setError(null);
    try {
      const user = await api.signup(email, password);
      setSentTo(user.email);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (sentTo) {
    return (
      <div className="card stack auth-card">
        <h1>Check your inbox</h1>
        <p>
          We sent a link to <strong>{sentTo}</strong>. Open it to verify your email, then log in.
        </p>
        <Link to="/login">Go to log in</Link>
      </div>
    );
  }

  return (
    <form
      className="card stack auth-card"
      onSubmit={(e) => {
        e.preventDefault();
        void signup();
      }}
    >
      <h1>Create an account</h1>
      <label>
        Email
        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
      </label>
      <label>
        Password (at least 8 characters)
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          minLength={8}
          maxLength={128}
          required
        />
      </label>
      {error && <p className="error">{error}</p>}
      <div>
        <button type="submit" disabled={busy}>
          Sign up
        </button>
      </div>
      <p className="muted">
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </form>
  );
}