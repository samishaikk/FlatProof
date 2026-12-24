import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { api, formatRupees, KIND_LABEL, STATUS_LABEL } from "../api";
import type { FlatDetail, Kind } from "../api";
import ProgressSteps from "../components/ProgressSteps";
import { flatProgress } from "../progress";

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

  const progress = flatProgress(flat.reports);
  const moveIn = flat.reports.find((r) => r.kind === "move_in");
  const moveOut = flat.reports.find((r) => r.kind === "move_out");
  const canStartMoveIn = !moveIn;
  const canStartMoveOut = moveIn?.status === "signed" && !moveOut;
  const canCompare = moveIn !== undefined && moveOut !== undefined;
  const canSettle = moveOut?.status === "signed";

  return (
    <div className="stack">
      <Link to="/">← All flats</Link>

      <div className="card stack">
        <h1>{flat.name}</h1>
        <p className="muted">
          {flat.address}, {flat.city}
          {flat.deposit_amount !== null && ` · Deposit ${formatRupees(flat.deposit_amount)}`}
        </p>
        <ProgressSteps steps={progress.steps} />
        <p>
          <strong>Next:</strong> {progress.next}
        </p>
      </div>

      <div className="card stack">
        <h2>Reports</h2>
        {flat.reports.length === 0 && (
          <p className="muted">No reports yet. Start the move-in report on the day you get the keys.</p>
        )}
        <ul className="list">
          {flat.reports.map((r) => (
            <li key={r.id} className="room-readonly row">
              <Link to={`/reports/${r.id}`}>
                <strong>{KIND_LABEL[r.kind]} report</strong>
              </Link>
              <span className={`badge ${r.status}`}>{STATUS_LABEL[r.status]}</span>
              <span className="muted">started {new Date(r.created_at).toLocaleDateString()}</span>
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
          {canCompare && (
            <Link className="button secondary" to={`/flats/${flat.id}/compare`}>
              Compare move-in and move-out
            </Link>
          )}
          {canSettle && (
            <Link className="button secondary" to={`/flats/${flat.id}/settlement`}>
              Deductions and refund
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}