import { useEffect, useState } from "react";

type Health = { status: string; database: string };

export default function HealthBadge() {
  const [health, setHealth] = useState<Health | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    fetch("/api/health")
      .then((res) => res.json())
      .then((data: Health) => setHealth(data))
      .catch(() => setOffline(true));
  }, []);

  if (offline) return <span className="health bad">API offline</span>;
  if (!health) return <span className="health muted">Checking…</span>;

  const ok = health.status === "ok";
  return (
    <span className={`health ${ok ? "ok" : "bad"}`}>
      API {health.status} · DB {health.database}
    </span>
  );
}