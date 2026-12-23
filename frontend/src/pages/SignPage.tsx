import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { api, formatDate, KIND_LABEL } from "../api";
import type { Report } from "../api";
import ReadOnlyRooms from "../components/ReadOnlyRooms";

export default function SignPage() {
  const { token = "" } = useParams();
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .getShared(token)
      .then(setReport)
      .catch((e: Error) => setError(e.message));
  }, [token]);

  async function sign() {
    setBusy(true);
    setError(null);
    try {
      setReport(await api.signShared(token, name));
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  if (error && !report) return <p className="error">{error}</p>;
  if (!report) return <p className="muted">Loading…</p>;

  const canListDeductions = report.kind === "move_out" && report.status === "signed";

  return (
    <div className="stack">
      <div className="card stack">
        <h1>{KIND_LABEL[report.kind]} report: please review</h1>
        <p className="muted">
          {report.flat.name} · {report.flat.address}, {report.flat.city}
        </p>
        <p>
          <strong>{report.tenant_name}</strong> recorded the condition of this flat and signed it on{" "}
          {formatDate(report.tenant_signed_at)}. Please check every room and photo. If you agree, sign below. If
          something is wrong, tell the tenant. They can reopen the report and fix it.
        </p>
      </div>

      <ReadOnlyRooms rooms={report.rooms} shareToken={token} />

      {report.status === "signed" ? (
        <div className="card stack">
          <p className="ok">
            ✓ Signed by {report.landlord_name} on {formatDate(report.signed_at)}. Download the PDF to keep your own copy.
          </p>
          <div className="row">
            <a className="button" href={`/api/share/${encodeURIComponent(token)}/pdf`}>
              Download PDF
            </a>
            {canListDeductions && (
              <Link className="button secondary" to={`/sign/${token}/deductions`}>
                Next: deductions from the deposit →
              </Link>
            )}
          </div>
        </div>
      ) : (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            void sign();
          }}
        >
          <h2>Sign as landlord</h2>
          <label className="check">
            <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />I have checked the
            rooms and photos, and they show the flat's condition correctly.
          </label>
          <label>
            Your full name
            <input value={name} onChange={(e) => setName(e.target.value)} minLength={2} maxLength={100} required />
          </label>
          {error && <p className="error">{error}</p>}
          <div>
            <button type="submit" disabled={busy || !agreed}>
              Sign report
            </button>
          </div>
        </form>
      )}

      <p className="muted">
        Report fingerprint (SHA-256): <code className="hash">{report.content_hash}</code>
      </p>
    </div>
  );
}