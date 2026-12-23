import { useState } from "react";

import { api, formatDate } from "../api";
import type { Report, Verify } from "../api";

type Props = { report: Report; onChange: (report: Report) => void };

export default function SigningPanel({ report, onChange }: Props) {
  const [name, setName] = useState("");
  const [landlordEmail, setLandlordEmail] = useState(report.landlord_email ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [verify, setVerify] = useState<Verify | null>(null);

  async function run(action: () => Promise<Report>, doneMessage: string | null = null) {
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      onChange(await action());
      setMessage(doneMessage);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function checkNow() {
    setBusy(true);
    setError(null);
    try {
      setVerify(await api.verifyReport(report.id));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const resendButton = (
    <button
      type="button"
      className="secondary"
      disabled={busy}
      onClick={() => void run(() => api.resendLink(report.id), `New link sent to ${report.landlord_email}`)}
    >
      Send a new link
    </button>
  );

  return (
    <div className="card stack">
      <h2>Signatures</h2>
      {error && <p className="error">{error}</p>}
      {message && <p className="ok">{message}</p>}

      {report.status === "draft" && (
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            void run(() => api.submitReport(report.id, name, landlordEmail));
          }}
        >
          <p className="muted">
            When every room has photos and notes, sign it. We email your landlord a private link to check and sign.
            After this the report is locked. You can reopen it until the landlord signs.
          </p>
          <label>
            Your full name
            <input value={name} onChange={(e) => setName(e.target.value)} minLength={2} maxLength={100} required />
          </label>
          <label>
            Landlord's email
            <input
              type="email"
              value={landlordEmail}
              onChange={(e) => setLandlordEmail(e.target.value)}
              maxLength={254}
              required
            />
          </label>
          <div>
            <button type="submit" disabled={busy}>
              Sign and email landlord
            </button>
          </div>
        </form>
      )}

      {report.status === "awaiting_landlord" && (
        <div className="stack">
          <p>
            Signed by <strong>{report.tenant_name}</strong> on {formatDate(report.tenant_signed_at)}. We emailed a link
            to <strong>{report.landlord_email}</strong>. It works until {formatDate(report.landlord_link_expires_at)}.
          </p>
          <div className="row">
            {resendButton}
            <button
              type="button"
              className="secondary"
              disabled={busy}
              onClick={() => void run(() => api.reopenReport(report.id))}
            >
              Reopen for changes
            </button>
          </div>
          <p className="muted">Sending a new link or reopening cancels the old link.</p>
        </div>
      )}

      {report.status === "signed" && (
        <div className="stack">
          <p>
            Tenant: <strong>{report.tenant_name}</strong> · {formatDate(report.tenant_signed_at)}
          </p>
          <p>
            Landlord: <strong>{report.landlord_name}</strong> ({report.landlord_email}) · {formatDate(report.signed_at)}
          </p>
          <div>
            <a className="button" href={`/api/reports/${report.id}/pdf`}>
              Download PDF
            </a>
          </div>
          {report.kind === "move_out" && (
            <div className="stack">
              <p className="muted">
                Your landlord uses their link to add deductions. If it expired or got lost, send a new one.
              </p>
              <div>{resendButton}</div>
            </div>
          )}
        </div>
      )}

      {report.content_hash && (
        <div className="stack">
          <p className="muted">
            Report fingerprint (SHA-256): <code className="hash">{report.content_hash}</code>
          </p>
          <div>
            <button type="button" className="secondary" disabled={busy} onClick={() => void checkNow()}>
              Check nothing has changed
            </button>
          </div>
          {verify &&
            (verify.ok ? (
              <p className="ok">✓ Matches. {verify.photos_checked} photos checked, nothing changed since signing.</p>
            ) : (
              <p className="error">
                ✗ Doesn't match. Report details changed: {verify.report_matches ? "no" : "yes"} · Photos changed:{" "}
                {verify.changed_photo_ids.length}
              </p>
            ))}
        </div>
      )}
    </div>
  );
}