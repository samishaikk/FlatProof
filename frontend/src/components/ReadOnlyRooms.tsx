import { photoUrl } from "../api";
import type { Room } from "../api";

type Props = { rooms: Room[]; shareToken?: string };

export default function ReadOnlyRooms({ rooms, shareToken }: Props) {
  return (
    <div className="card stack">
      <h2>Rooms</h2>
      <ul className="list">
        {rooms.map((room) => (
          <li key={room.id} className="room-readonly stack">
            <div className="row">
              <strong>{room.name}</strong>
              <span className={`condition ${room.condition}`}>{room.condition}</span>
            </div>
            {room.notes && <p>{room.notes}</p>}
            {room.photos.length === 0 && <p className="muted">No photos</p>}
            <div className="photos">
              {room.photos.map((photo) => (
                <figure key={photo.id} className="photo">
                  <a href={photoUrl(photo, shareToken)} target="_blank" rel="noreferrer">
                    <img src={photoUrl(photo, shareToken)} alt={`${room.name} photo`} loading="lazy" />
                  </a>
                  <figcaption title={photo.sha256}>#{photo.sha256.slice(0, 8)}</figcaption>
                </figure>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}