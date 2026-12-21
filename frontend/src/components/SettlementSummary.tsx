import { formatRupees } from "../api";
import type { Settlement } from "../api";

export default function SettlementSummary({ data }: { data: Settlement }) {
  return (
    <div className="card summary">
      <div>
        <p className="muted">Deposit</p>
        <strong>{data.deposit_amount === null ? "not set" : formatRupees(data.deposit_amount)}</strong>
      </div>
      <div>
        <p className="muted">Accepted</p>
        <strong>{formatRupees(data.total_accepted)}</strong>
      </div>
      <div>
        <p className="muted">Waiting for tenant</p>
        <strong>{formatRupees(data.total_proposed)}</strong>
      </div>
      <div>
        <p className="muted">Disputed</p>
        <strong>{formatRupees(data.total_disputed)}</strong>
      </div>
      <div>
        <p className="muted">Refund so far</p>
        <strong className="refund">{data.refund === null ? "—" : formatRupees(data.refund)}</strong>
      </div>
    </div>
  );
}