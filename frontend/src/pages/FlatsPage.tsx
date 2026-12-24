import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";

import { api, formatRupees } from "../api";
import type { FlatDetail } from "../api";
import ProgressSteps from "../components/ProgressSteps";
import { flatProgress } from "../progress";

const EMPTY_FORM = { name: "", address: "", city: "Hyderabad", deposit: "" };

export default function FlatsPage() {
  const navigate = useNavigate();
  const [flats, setFlats] = useState<FlatDetail[] | null>(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api
      .listFlats()
      .then(setFlats)
      .catch((e: Error) => setError(e.message));
  }, []);

  async function save() {
    setSaving(true);
    setError(null);
    try {
      const flat = await api.createFlat({
        name: form.name,
        address: form.address,
        city: form.city,
        deposit_amount: form.deposit === "" ? null : Number(form.deposit),
      });
      navigate(`/flats/${flat.id}`);
    } catch (e) {
      setError((e as Error).message);
      setSaving(false);
    }
  }

  const noFlats = flats?.length === 0;
  const formOpen = showForm || noFlats;

  return (
    <div className="stack">
      <div className="page-head">
        <div>
          <h1>Your flats</h1>
          <p className="muted">Each flat keeps its move-in report, move-out report and refund together.</p>
        </div>
        {!formOpen && <button onClick={() => setShowForm(true)}>+ Add a flat</button>}
      </div>

      {error && !formOpen && <p className="error">{error}</p>}

      {formOpen && (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            void save();
          }}
        >
          <h2>{noFlats ? "Add your first flat" : "Add a flat"}</h2>
          <label>
            Name
            <input
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="2BHK near Madhapur metro"
              maxLength={120}
              required
            />
          </label>
          <label>
            Address
            <input
              value={form.address}
              onChange={(e) => setForm({ ...form, address: e.target.value })}
              placeholder="Flat 302, Example Residency"
              maxLength={300}
              required
            />
          </label>
          <label>
            City
            <input
              value={form.city}
              onChange={(e) => setForm({ ...form, city: e.target.value })}
              maxLength={80}
              required
            />
          </label>
          <label>
            Security deposit (₹, optional)
            <input
              type="number"
              value={form.deposit}
              onChange={(e) => setForm({ ...form, deposit: e.target.value })}
              min={0}
              step={1}
              placeholder="30000"
            />
          </label>
          {error && <p className="error">{error}</p>}
          <div className="row">
            <button type="submit" disabled={saving}>
              {saving ? "Saving…" : "Add flat"}
            </button>
            {!noFlats && (
              <button type="button" className="secondary" onClick={() => setShowForm(false)}>
                Cancel
              </button>
            )}
          </div>
        </form>
      )}

      {flats === null && !error && <p className="muted">Loading…</p>}

      {flats && flats.length > 0 && (
        <div className="flat-grid">
          {flats.map((flat) => {
            const progress = flatProgress(flat.reports);
            return (
              <Link key={flat.id} to={`/flats/${flat.id}`} className="card flat-card">
                <div>
                  <h2>{flat.name}</h2>
                  <p className="muted">
                    {flat.address}, {flat.city}
                  </p>
                </div>
                <ProgressSteps steps={progress.steps} />
                <p>
                  <strong>Next:</strong> {progress.next}
                </p>
                {flat.deposit_amount !== null && (
                  <p className="muted">Deposit {formatRupees(flat.deposit_amount)}</p>
                )}
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}