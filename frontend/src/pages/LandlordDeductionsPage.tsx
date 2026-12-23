import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { api, photoUrl } from "../api";
import type { Settlement } from "../api";
import DeductionItem from "../components/DeductionItem";
import SettlementSummary from "../components/SettlementSummary";

export default function LandlordDeductionsPage() {
  const { token = "" } = useParams();
  const [data, setData] = useState<Settlement | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [roomId, setRoomId] = useState<number | null>(null);
  const [photoId, setPhotoId] = useState<number | null>(null);
  const [description, setDescription] = useState("");
  const [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(
    () =>
      api
        .getSharedSettlement(token)
        .then(setData)
        .catch((e: Error) => setError(e.message)),
    [token],
  );

  useEffect(() => {
    void load();
  }, [load]);

  async function propose() {
    if (roomId === null || photoId === null) {
      setError("Choose a room and an evidence photo");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.proposeDeduction(token, { room_id: roomId, photo_id: photoId, description, amount: Number(amount) });
      setRoomId(null);
      setPhotoId(null);
      setDescription("");
      setAmount("");
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function withdraw(deductionId: number) {
    if (!window.confirm("Withdraw this deduction?")) return;
    setError(null);
    try {
      await api.withdrawDeduction(token, deductionId);
      await load();
    } catch (e) {
      setError((e as Error).message);
    }
  }

  if (error && !data) return <p className="error">{error}</p>;
  if (!data) return <p className="muted">Loading…</p>;

  const selectedRoom = data.worse_rooms.find((room) => room.id === roomId) ?? null;

  return (
    <div className="stack">
      <Link to={`/sign/${token}`}>← Move-out report</Link>

      <div className="card stack">
        <h1>Deductions for {data.flat.name}</h1>
        <p className="muted">
          You can only deduct for rooms that are in worse condition than at move-in, and each deduction needs a photo
          as evidence. The tenant will accept or dispute each one.
        </p>
      </div>

      <SettlementSummary data={data} />
      {error && <p className="error">{error}</p>}

      <div className="card stack">
        <h2>Your deductions</h2>
        {data.deductions.length === 0 && <p className="muted">None yet.</p>}
        <ul className="list">
          {data.deductions.map((deduction) => (
            <DeductionItem key={deduction.id} deduction={deduction} shareToken={token}>
              {deduction.status === "proposed" && (
                <div>
                  <button type="button" className="danger" onClick={() => void withdraw(deduction.id)}>
                    Withdraw
                  </button>
                </div>
              )}
            </DeductionItem>
          ))}
        </ul>
      </div>

      {data.worse_rooms.length === 0 ? (
        <p className="card muted">No room is in worse condition than at move-in, so there is nothing to deduct.</p>
      ) : (
        <form
          className="card stack"
          onSubmit={(e) => {
            e.preventDefault();
            void propose();
          }}
        >
          <h2>Add a deduction</h2>
          <label>
            Room
            <select
              value={roomId ?? ""}
              onChange={(e) => {
                setRoomId(e.target.value ? Number(e.target.value) : null);
                setPhotoId(null);
              }}
              required
            >
              <option value="">Choose a room that got worse</option>
              {data.worse_rooms.map((room) => (
                <option key={room.id} value={room.id}>
                  {room.name} ({room.condition})
                </option>
              ))}
            </select>
          </label>

          {selectedRoom && (
            <div className="stack">
              <p className="muted">Pick the photo that shows the damage:</p>
              {selectedRoom.photos.length === 0 && <p className="muted">This room has no photos.</p>}
              <div className="photos">
                {selectedRoom.photos.map((photo) => (
                  <button
                    key={photo.id}
                    type="button"
                    className={`photo-pick ${photo.id === photoId ? "selected" : ""}`}
                    onClick={() => setPhotoId(photo.id)}
                  >
                    <img src={photoUrl(photo, token)} alt={`${selectedRoom.name} photo`} />
                  </button>
                ))}
              </div>
            </div>
          )}

          <label>
            What is being charged for
            <input
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Replace broken kitchen tap"
              minLength={3}
              maxLength={200}
              required
            />
          </label>
          <label>
            Amount (₹)
            <input
              type="number"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              min={1}
              step={1}
              required
            />
          </label>
          <div>
            <button type="submit" disabled={busy}>
              Add deduction
            </button>
          </div>
        </form>
      )}
    </div>
  );
}