import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiFetch } from "../api/client";
import { useAuth } from "../context/AuthContext";

export interface TripSummary {
  id: string;
  title: string;
  start_date: string;
  end_date: string;
  party_size: number;
  base_currency: string;
  budget_cap: string;
  status: string;
  my_role: string;
  my_invite_status: string;
}

const inputStyle: React.CSSProperties = {
  width: "100%",
  padding: "0.55rem 0.7rem",
  borderRadius: "6px",
  border: "1px solid var(--border)",
  background: "var(--bg)",
  color: "var(--text)",
  marginTop: "0.25rem",
};

export function TripsPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [trips, setTrips] = useState<TripSummary[]>([]);
  const [title, setTitle] = useState("");
  const [startDate, setStartDate] = useState("2027-02-10");
  const [endDate, setEndDate] = useState("2027-02-15");
  const [partySize, setPartySize] = useState(2);
  const [currency, setCurrency] = useState("USD");
  const [budgetCap, setBudgetCap] = useState("1500.00");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) {
      navigate("/login");
      return;
    }
    apiFetch<TripSummary[]>("/api/v1/trips/")
      .then(setTrips)
      .catch((err: Error) => setError(err.message));
  }, [user, navigate]);

  const createTrip = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await apiFetch<TripSummary>("/api/v1/trips/", {
        method: "POST",
        body: JSON.stringify({
          title,
          start_date: startDate,
          end_date: endDate,
          party_size: Number(partySize),
          base_currency: currency,
          budget_cap: budgetCap,
        }),
      });
      setTrips((prev) => [created, ...prev]);
      setTitle("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create trip.");
    }
  };

  return (
    <div style={{ display: "grid", gap: "1.5rem" }}>
      <section aria-labelledby="new-trip-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h1 id="new-trip-heading" style={{ marginTop: 0 }}>Create a New Trip Workspace</h1>
        {error && <p role="alert" style={{ color: "var(--warn)" }}>{error}</p>}

        <form onSubmit={createTrip} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "0.85rem" }}>
          <label style={{ gridColumn: "1 / -1" }}>
            Trip Title
            <input type="text" required value={title} onChange={(e) => setTitle(e.target.value)} style={inputStyle} placeholder="Tokyo & Kyoto Spring Journey" />
          </label>
          <label>
            Start Date
            <input type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} style={inputStyle} />
          </label>
          <label>
            End Date
            <input type="date" required value={endDate} onChange={(e) => setEndDate(e.target.value)} style={inputStyle} />
          </label>
          <label>
            Party Size
            <input type="number" min={1} required value={partySize} onChange={(e) => setPartySize(Number(e.target.value))} style={inputStyle} />
          </label>
          <label>
            Currency
            <input type="text" maxLength={3} required value={currency} onChange={(e) => setCurrency(e.target.value.toUpperCase())} style={inputStyle} />
          </label>
          <label>
            Budget Cap
            <input type="text" required pattern="^\d+(\.\d{1,2})?$" value={budgetCap} onChange={(e) => setBudgetCap(e.target.value)} style={inputStyle} />
          </label>
          <div style={{ gridColumn: "1 / -1" }}>
            <button type="submit" style={{ padding: "0.65rem 1.25rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}>
              Create Trip
            </button>
          </div>
        </form>
      </section>

      <section aria-labelledby="trip-list-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h2 id="trip-list-heading" style={{ marginTop: 0 }}>My Trips ({trips.length})</h2>
        {trips.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>No trips yet. Create your first trip above.</p>
        ) : (
          <div style={{ display: "grid", gap: "0.85rem" }}>
            {trips.map((t) => (
              <article key={t.id} style={{ border: "1px solid var(--border)", borderRadius: "8px", padding: "1rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
                <div>
                  <h3 style={{ margin: "0 0 0.25rem" }}>
                    <Link to={`/trips/${t.id}`} style={{ color: "var(--accent)", textDecoration: "none" }}>{t.title}</Link>
                  </h3>
                  <p style={{ margin: 0, color: "var(--muted)", fontSize: "0.9rem" }}>
                    {t.start_date} to {t.end_date} • Party of {t.party_size} • Budget: {t.base_currency} {t.budget_cap}
                  </p>
                </div>
                <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                  <span style={{ padding: "0.2rem 0.6rem", borderRadius: "999px", border: "1px solid var(--border)", fontSize: "0.8rem" }}>
                    {t.status}
                  </span>
                  <span style={{ padding: "0.2rem 0.6rem", borderRadius: "999px", border: "1px solid var(--accent)", color: "var(--accent)", fontSize: "0.8rem" }}>
                    {t.my_role} ({t.my_invite_status})
                  </span>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}