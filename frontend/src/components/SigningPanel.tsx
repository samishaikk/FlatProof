import { useState } from "react";

import { api, formatDate, KIND_LABEL } from "../api";
import type { Report, Verify } from "../api";

type Props = { report: Report; onChange: (report: Report) => void };

export default function SigningPanel({ report, onChange }: Props) {
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [verify, setVerify] = useState<Verify | null>(null);

  const shareLink = report.share_token ? `${window.location.origin}/sign/${report.share_token}` : "";
  const reportName = `${KIND_LABEL[report.kind].toLowerCase()} report`;
  const whatsappText = `Please check and sign the ${reportName} for ${report.flat.name}: ${shareLink}`;

  async function run(action: () => Promise<Report>) {
    setBusy(true);
    setError(null);
    try {
      onChange(await action());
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

  async function copyLink() {
    await navigator.clipboard.writeText(shareLink);
    setCopied(true);
  }

  return (
    <div className="card stack">
      <h2>Signatures</h2>
      {error && <p className="error">{error}</p>}

      {report.status === "draft" && (
        <form
          className="stack"
          onSubmit={(e) => {
            e.preventDefault();
            void run(() => api.submitReport(report.id, name));
          }}
        >
          <p className="muted">
            When every room has photos and notes, sign it and send the link to your landlord. After this the report
            is locked. You can reopen it until the landlord signs.
          </p>
          <label>
            Your full name
            <input value={name} onChange={(e) => setName(e.target.value)} minLength={2} maxLength={100} required />
          </label>
          <div>
            <button type="submit" disabled={busy}>
              Sign and get landlord link
            </button>
          </div>
        </form>
      )}

      {report.status === "awaiting_landlord" && (
        <div className="stack">
          <p>
            Signed by <strong>{report.tenant_name}</strong> on {formatDate(report.tenant_signed_at)}. Waiting for the
            landlord.
          </p>
          <label>
            Link for your landlord
            <input value={shareLink} readOnly onFocus={(e) => e.target.select()} />
          </label>
          <div className="row">
            <button type="button" onClick={() => void copyLink()}>
              {copied ? "Copied" : "Copy link"}
            </button>
            <a
              className="button secondary"
              href={`https://wa.me/?text=${encodeURIComponent(whatsappText)}`}
              target="_blank"
              rel="noreferrer"
            >
              Share on WhatsApp
            </a>
            <button
              type="button"
              className="secondary"
              disabled={busy}
              onClick={() => void run(() => api.reopenReport(report.id))}
            >
              Reopen for changes
            </button>
          </div>
          <p className="muted">Reopening cancels this link.</p>
        </div>
      )}

      {report.status === "signed" && (
        <div className="stack">
          <p>
            Tenant: <strong>{report.tenant_name}</strong> · {formatDate(report.tenant_signed_at)}
          </p>
          <p>
            Landlord: <strong>{report.landlord_name}</strong> · {formatDate(report.signed_at)}
          </p>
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