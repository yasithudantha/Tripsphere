import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { StatusBadge } from "../components/StatusBadge";

interface ReadinessResponse {
  status: string;
  dependencies: {
    postgres: string;
    postgis: string;
    redis: string;
  };
}

export function SystemStatusPage() {
  const [data, setData] = useState<ReadinessResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<ReadinessResponse>("/readyz")
      .then(setData)
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <section aria-labelledby="status-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
      <h1 id="status-heading" style={{ marginTop: 0 }}>TripSphere Core Infrastructure Status</h1>
      <p style={{ color: "var(--muted)" }}>
        Phase 1 verification dashboard checking live connections to PostgreSQL, PostGIS, Redis, and Django ASGI.
      </p>

      {error && <p role="alert" style={{ color: "var(--warn)" }}>Error: {error}</p>}

      {data && (
        <div style={{ display: "grid", gap: "1rem", marginTop: "1.25rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span>Overall API Readiness</span>
            <StatusBadge label={data.status.toUpperCase()} healthy={data.status === "ready"} />
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span>PostgreSQL 16 (System of Record)</span>
            <StatusBadge label={data.dependencies.postgres} healthy={data.dependencies.postgres === "ok"} />
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span>PostGIS Spatial Extension</span>
            <StatusBadge label={data.dependencies.postgis} healthy={data.dependencies.postgis !== "error"} />
          </div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span>Redis 7 (Celery & Channels Broker)</span>
            <StatusBadge label={data.dependencies.redis} healthy={data.dependencies.redis === "ok"} />
          </div>
        </div>
      )}
    </section>
  );
}