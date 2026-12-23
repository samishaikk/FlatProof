import { useState } from "react";
import { Link, useSearchParams } from "react-router";

import { api } from "../api";

export default function VerifyEmailPage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function verify() {
    setBusy(true);
    setError(null);
    try {
      await api.verifyEmail(token);
      setDone(true);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (done) {
    return (
      <div className="card stack auth-card">
        <h1>Email verified</h1>
        <p>You can log in now.</p>
        <Link to="/login">Go to log in</Link>
      </div>
    );
  }

  return (
    <div className="card stack auth-card">
      <h1>Verify your email</h1>
      {!token && <p className="error">This link is missing its token. Open the link from the email again.</p>}
      {error && <p className="error">{error}</p>}
      <div>
        <button type="button" disabled={busy || !token} onClick={() => void verify()}>
          Verify my email
        </button>
      </div>
    </div>
  );
}