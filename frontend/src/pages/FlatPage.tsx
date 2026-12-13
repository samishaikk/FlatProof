import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { api, KIND_LABEL } from "../api";
import type { FlatDetail, Kind } from "../api";

export default function FlatPage() {
  const { flatId } = useParams();
  const id = Number(flatId);
  const navigate = useNavigate();
  const [flat, setFlat] = useState<FlatDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .getFlat(id)
      .then(setFlat)
      .catch((e: Error) => setError(e.message));
  }, [id]);

  async function startReport(kind: Kind) {
    setBusy(true);
    setError(null);
    try {
      const report = await api.createReport(id, kind);
      navigate(`/reports/${report.id}`);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  if (error && !flat) return <p className="error">{error}</p>;
  if (!flat) return <p className="muted">Loading…</p>;

  const kinds = flat.reports.map((r) => r.kind);
  const canStartMoveIn = !kinds.includes("move_in");
  const canStartMoveOut = kinds.includes("move_in") && !kinds.includes("move_out");

  return (
    <div className="stack">
      <Link to="/">← All flats</Link>

      <div className="card">
        <h1>{flat.name}</h1>
        <p className="muted">
          {flat.address}, {flat.city}
        </p>
      </div>

      <div className="card stack">
        <h2>Reports</h2>
        {flat.reports.length === 0 && (
          <p className="muted">No reports yet. Start the move-in report on the day you get the keys.</p>
        )}
        <ul className="list">
          {flat.reports.map((r) => (
            <li key={r.id} className="row">
              <Link to={`/reports/${r.id}`}>{KIND_LABEL[r.kind]} report</Link>
              <span className={`badge ${r.status}`}>{r.status}</span>
              <span className="muted">{new Date(r.created_at).toLocaleDateString()}</span>
            </li>
          ))}
        </ul>

        {error && <p className="error">{error}</p>}
        <div className="row">
          {canStartMoveIn && (
            <button disabled={busy} onClick={() => void startReport("move_in")}>
              Start move-in report
            </button>
          )}
          {canStartMoveOut && (
            <button disabled={busy} onClick={() => void startReport("move_out")}>
              Start move-out report
            </button>
          )}
        </div>
      </div>
    </div>
  );
}