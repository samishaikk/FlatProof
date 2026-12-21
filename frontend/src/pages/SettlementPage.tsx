import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { api } from "../api";
import type { Deduction, Settlement } from "../api";
import DeductionItem from "../components/DeductionItem";
import SettlementSummary from "../components/SettlementSummary";

export default function SettlementPage() {
  const { flatId } = useParams();
  const id = Number(flatId);
  const [data, setData] = useState<Settlement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [comments, setComments] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(
    () =>
      api
        .getSettlement(id)
        .then(setData)
        .catch((e: Error) => setError(e.message)),
    [id],
  );

  useEffect(() => {
    void load();
  }, [load]);

  async function respond(deduction: Deduction, decision: "accepted" | "disputed") {
    setBusyId(deduction.id);
    setError(null);
    try {
      await api.respondToDeduction(deduction.id, decision, comments[deduction.id] ?? "");
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusyId(null);
    }
  }

  if (error && !data) return <p className="error">{error}</p>;
  if (!data) return <p className="muted">Loading…</p>;

  return (
    <div className="stack">
      <Link to={`/flats/${id}`}>← {data.flat.name}</Link>

      <div className="card stack">
        <h1>Deductions and refund</h1>
        <p className="muted">
          Each deduction points to a room that got worse and a photo. Accept it if it's fair. If not, dispute it and
          say why. Disputed amounts are not taken from the refund here.{" "}
          <Link to={`/flats/${id}/compare`}>See move-in vs move-out</Link>
        </p>
      </div>

      <SettlementSummary data={data} />
      {error && <p className="error">{error}</p>}

      <div className="card stack">
        <h2>Deductions from your landlord</h2>
        {data.deductions.length === 0 && <p className="muted">Your landlord hasn't added any deductions.</p>}
        <ul className="list">
          {data.deductions.map((deduction) => (
            <DeductionItem key={deduction.id} deduction={deduction}>
              {deduction.status === "proposed" && (
                <div className="stack">
                  <textarea
                    placeholder="Reason, if you dispute it"
                    maxLength={1000}
                    value={comments[deduction.id] ?? ""}
                    onChange={(e) => setComments({ ...comments, [deduction.id]: e.target.value })}
                  />
                  <div className="row">
                    <button
                      type="button"
                      disabled={busyId === deduction.id}
                      onClick={() => void respond(deduction, "accepted")}
                    >
                      Accept
                    </button>
                    <button
                      type="button"
                      className="danger"
                      disabled={busyId === deduction.id}
                      onClick={() => void respond(deduction, "disputed")}
                    >
                      Dispute
                    </button>
                  </div>
                </div>
              )}
            </DeductionItem>
          ))}
        </ul>
      </div>
    </div>
  );
}