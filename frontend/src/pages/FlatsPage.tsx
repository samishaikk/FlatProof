import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";

import { api } from "../api";
import type { Flat } from "../api";

const EMPTY_FORM = { name: "", address: "", city: "Hyderabad", deposit: "" };

export default function FlatsPage() {
  const navigate = useNavigate();
  const [flats, setFlats] = useState<Flat[] | null>(null);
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

  return (
    <div className="stack">
      <h1>Your flats</h1>

      <form
        className="card stack"
        onSubmit={(e) => {
          e.preventDefault();
          void save();
        }}
      >
        <h2>Add a flat</h2>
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
        <div>
          <button type="submit" disabled={saving}>
            {saving ? "Saving…" : "Add flat"}
          </button>
        </div>
      </form>

      <div className="card stack">
        <h2>All flats</h2>
        {flats === null && !error && <p className="muted">Loading…</p>}
        {flats?.length === 0 && <p className="muted">No flats yet. Add your first one above.</p>}
        <ul className="list">
          {flats?.map((flat) => (
            <li key={flat.id}>
              <Link to={`/flats/${flat.id}`}>{flat.name}</Link>
              <span className="muted">
                {" "}
                · {flat.address}, {flat.city}
              </span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}