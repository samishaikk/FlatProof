import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { api, CONDITIONS, KIND_LABEL } from "../api";
import type { Condition, Report, Room } from "../api";

const EMPTY_ROOM = { name: "", condition: "good" as Condition, notes: "" };
const SUGGESTED_ROOMS = ["Hall", "Kitchen", "Bedroom 1", "Bedroom 2", "Bathroom", "Balcony"];

export default function ReportPage() {
  const { reportId } = useParams();
  const id = Number(reportId);
  const [report, setReport] = useState<Report | null>(null);
  const [newRoom, setNewRoom] = useState(EMPTY_ROOM);
  const [error, setError] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    api
      .getReport(id)
      .then(setReport)
      .catch((e: Error) => setError(e.message));
  }, [id]);

  function replaceRoom(updated: Room) {
    setReport((r) => r && { ...r, rooms: r.rooms.map((room) => (room.id === updated.id ? updated : room)) });
  }

  async function addRoom() {
    setAdding(true);
    setError(null);
    try {
      const room = await api.addRoom(id, newRoom);
      setReport((r) => r && { ...r, rooms: [...r.rooms, room] });
      setNewRoom(EMPTY_ROOM);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setAdding(false);
    }
  }

  async function updateRoom(room: Room, changes: { condition?: Condition; notes?: string }) {
    setError(null);
    try {
      replaceRoom(await api.updateRoom(room.id, changes));
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function deleteRoom(room: Room) {
    if (!window.confirm(`Remove ${room.name} from this report?`)) return;
    setError(null);
    try {
      await api.deleteRoom(room.id);
      setReport((r) => r && { ...r, rooms: r.rooms.filter((x) => x.id !== room.id) });
    } catch (e) {
      setError((e as Error).message);
    }
  }

  if (error && !report) return <p className="error">{error}</p>;
  if (!report) return <p className="muted">Loading…</p>;

  const locked = report.status === "signed";
  const damaged = report.rooms.filter((r) => r.condition === "damaged").length;
  const usedNames = new Set(report.rooms.map((r) => r.name));

  return (
    <div className="stack">
      <Link to={`/flats/${report.flat_id}`}>← Back to flat</Link>

      <div className="card row">
        <h1>{KIND_LABEL[report.kind]} report</h1>
        <span className={`badge ${report.status}`}>{report.status}</span>
        <span className="muted">
          {report.rooms.length} rooms · {damaged} damaged
        </span>
      </div>

      {locked && <p className="muted">This report is signed. It can't be changed any more.</p>}
      {error && <p className="error">{error}</p>}

      <div className="card stack">
        <h2>Rooms</h2>
        {report.rooms.length === 0 && <p className="muted">No rooms yet. Add them below.</p>}
        <ul className="list">
          {report.rooms.map((room) => (
            <li key={room.id} className="room">
              <strong>{room.name}</strong>
              <select
                value={room.condition}
                disabled={locked}
                onChange={(e) => void updateRoom(room, { condition: e.target.value as Condition })}
              >
                {CONDITIONS.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
              <button className="danger" disabled={locked} onClick={() => void deleteRoom(room)}>
                Remove
              </button>
              <textarea
                defaultValue={room.notes}
                disabled={locked}
                placeholder="Scratches, stains, what works and what doesn't…"
                maxLength={2000}
                onBlur={(e) => {
                  const notes = e.target.value.trim();
                  if (notes !== room.notes) void updateRoom(room, { notes });
                }}
              />
            </li>
          ))}
        </ul>
      </div>

      {!locked && (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            void addRoom();
          }}
        >
          <h2>Add a room</h2>
          <div className="row">
            {SUGGESTED_ROOMS.filter((name) => !usedNames.has(name)).map((name) => (
              <button
                key={name}
                type="button"
                className="secondary"
                onClick={() => setNewRoom({ ...newRoom, name })}
              >
                {name}
              </button>
            ))}
          </div>
          <label>
            Room name
            <input
              value={newRoom.name}
              onChange={(e) => setNewRoom({ ...newRoom, name: e.target.value })}
              maxLength={60}
              required
            />
          </label>
          <label>
            Condition
            <select
              value={newRoom.condition}
              onChange={(e) => setNewRoom({ ...newRoom, condition: e.target.value as Condition })}
            >
              {CONDITIONS.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label>
            Notes
            <textarea
              value={newRoom.notes}
              onChange={(e) => setNewRoom({ ...newRoom, notes: e.target.value })}
              maxLength={2000}
            />
          </label>
          <div>
            <button type="submit" disabled={adding}>
              {adding ? "Adding…" : "Add room"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}