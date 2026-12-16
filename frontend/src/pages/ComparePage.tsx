import { useEffect, useState } from "react";
import { Link, useParams } from "react-router";

import { api, photoUrl, STATUS_LABEL } from "../api";
import type { Comparison, Room } from "../api";

function RoomSide({ title, room }: { title: string; room: Room | null }) {
  return (
    <div className="compare-side">
      <p className="muted">{title}</p>
      {room === null ? (
        <p className="muted">Not in this report</p>
      ) : (
        <>
          <div>
            <span className={`condition ${room.condition}`}>{room.condition}</span>
          </div>
          {room.notes && <p>{room.notes}</p>}
          {room.photos.length === 0 && <p className="muted">No photos</p>}
          <div className="photos">
            {room.photos.map((photo) => (
              <figure key={photo.id} className="photo">
                <a href={photoUrl(photo)} target="_blank" rel="noreferrer">
                  <img src={photoUrl(photo)} alt={`${room.name} photo`} loading="lazy" />
                </a>
              </figure>
            ))}
          </div>
        </>
      )}
    </div>
  );
}

export default function ComparePage() {
  const { flatId } = useParams();
  const id = Number(flatId);
  const [data, setData] = useState<Comparison | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getComparison(id)
      .then(setData)
      .catch((e: Error) => setError(e.message));
  }, [id]);

  if (error) return <p className="error">{error}</p>;
  if (!data) return <p className="muted">Loading…</p>;

  return (
    <div className="stack">
      <Link to={`/flats/${id}`}>← {data.flat.name}</Link>

      <div className="card stack">
        <h1>Move-in vs move-out</h1>
        <div className="row">
          <span className="muted">Move-in</span>
          <span className={`badge ${data.move_in.status}`}>{STATUS_LABEL[data.move_in.status]}</span>
          <span className="muted">· Move-out</span>
          <span className={`badge ${data.move_out.status}`}>{STATUS_LABEL[data.move_out.status]}</span>
        </div>
        <p>
          {data.rows.length} rooms compared · <strong>{data.rooms_worse} got worse</strong>
        </p>
        {data.move_out.status !== "signed" && (
          <p className="muted">The move-out report isn't signed yet, so this comparison can still change.</p>
        )}
      </div>

      {data.rows.map((row) => (
        <div key={row.name} className={`card stack compare-row ${row.got_worse ? "worse" : ""}`}>
          <div className="row">
            <h2>{row.name}</h2>
            {row.got_worse && <span className="condition damaged">got worse</span>}
          </div>
          <div className="compare-grid">
            <RoomSide title="Move-in" room={row.move_in} />
            <RoomSide title="Move-out" room={row.move_out} />
          </div>
        </div>
      ))}
    </div>
  );
}