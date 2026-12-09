import { useEffect, useState } from "react";
import { api } from "../api.js";

// Shows which backend host answered through Nginx, and whether its database is up.
export default function HealthBadge() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  const load = async () => {
    try {
      setHealth(await api("/health"));
      setError(null);
    } catch (err) {
      setHealth(null);
      setError(err.message);
    }
  };

  useEffect(() => {
    load();
    const t = setInterval(load, 15000);
    return () => clearInterval(t);
  }, []);

  if (error) return <span className="health down">API: {error}</span>;
  if (!health) return <span className="health">API: checking…</span>;
  return (
    <span className={`health ${health.database_reachable ? "up" : "down"}`}>
      API served by <b>{health.hostname}</b> ({health.ip}) · database{" "}
      {health.database_reachable ? "reachable" : "UNREACHABLE"}
    </span>
  );
}
