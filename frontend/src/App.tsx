import { useEffect, useState } from "react";

type Health = { status: string; database: string };

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/health")
      .then((res) => res.json())
      .then((data: Health) => setHealth(data))
      .catch(() => setError("API not reachable"));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui", padding: "2rem" }}>
      <h1>FlatProof</h1>
      <p>Move-in and move-out evidence for rental deposits.</p>

      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {!error && !health && <p>Checking…</p>}
      {health && (
        <p>
          API: <strong>{health.status}</strong> · Database: <strong>{health.database}</strong>
        </p>
      )}
    </main>
  );
}