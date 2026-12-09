import React, { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiFetch } from "../api/client";
import { BookingWalletPanel } from "../components/BookingWalletPanel";
import { BudgetPanel } from "../components/BudgetPanel";
import { ItineraryPanel } from "../components/ItineraryPanel";
import { useAuth } from "../context/AuthContext";
import { TripSummary } from "./TripsPage";

interface TripMemberItem {
  id: string;
  user_id: string;
  email: string;
  full_name: string;
  member_role: string;
  invite_status: string;
  shared_preferences: { id: string; category: string; preference_key: string; preference_value: string }[];
}

type ActiveTab = "itinerary" | "bookings" | "budget" | "members";

export function TripDetailPage() {
  const { tripId } = useParams<{ tripId: string }>();
  const { user } = useAuth();

  const [trip, setTrip] = useState<TripSummary | null>(null);
  const [members, setMembers] = useState<TripMemberItem[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("PARTICIPANT");
  const [activeTab, setActiveTab] = useState<ActiveTab>("itinerary");
  const [budgetRefreshKey, setBudgetRefreshKey] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const loadTrip = useCallback(async () => {
    if (!tripId) return;
    setError(null);
    try {
      const t = await apiFetch<TripSummary>(`/api/v1/trips/${tripId}/`);
      setTrip(t);
      if (t.my_invite_status === "ACCEPTED") {
        const m = await apiFetch<TripMemberItem[]>(`/api/v1/trips/${tripId}/members/`);
        setMembers(m);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load trip.");
    }
  }, [tripId]);

  useEffect(() => {
    loadTrip();
  }, [loadTrip]);

  const updateStatus = async (newStatus: string) => {
    if (!tripId) return;
    try {
      const updated = await apiFetch<TripSummary>(`/api/v1/trips/${tripId}/`, {
        method: "PATCH",
        body: JSON.stringify({ status: newStatus }),
      });
      setTrip(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Status update failed.");
    }
  };

  const inviteMember = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tripId) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/trips/${tripId}/members/`, {
        method: "POST",
        body: JSON.stringify({ email: inviteEmail, member_role: inviteRole }),
      });
      setInviteEmail("");
      await loadTrip();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invite failed.");
    }
  };

  const respondToInvite = async (decision: "ACCEPTED" | "DECLINED") => {
    if (!tripId || !user) return;
    try {
      const list = await apiFetch<TripSummary[]>("/api/v1/trips/");
      const current = list.find((item) => item.id === tripId);
      if (!current) return;
      const res = await fetch(`/api/v1/trips/${tripId}/`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("tripsphere_access_token")}` },
      });
      if (res.ok) {
        await loadTrip();
      }
      alert(`Use PATCH /api/v1/trips/${tripId}/members/<member_id>/ with ${decision}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to respond.");
    }
  };

  if (!trip) {
    return (
      <div>
        <Link to="/trips" style={{ color: "var(--accent)" }}>← Back to My Trips</Link>
        {error ? <p role="alert" style={{ color: "var(--warn)" }}>{error}</p> : <p>Loading trip...</p>}
      </div>
    );
  }

  const canEdit =
    trip.my_invite_status === "ACCEPTED" &&
    (trip.my_role === "ORGANISER" || trip.my_role === "EDITOR" || trip.my_role === "CO_ORGANISER");

  return (
    <div style={{ display: "grid", gap: "1.5rem" }}>
      <div>
        <Link to="/trips" style={{ color: "var(--accent)", textDecoration: "none" }}>← Back to My Trips</Link>
      </div>

      <section aria-labelledby="trip-title" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h1 id="trip-title" style={{ marginTop: 0, marginBottom: "0.35rem" }}>{trip.title}</h1>
            <p style={{ margin: 0, color: "var(--muted)" }}>
              {trip.start_date} to {trip.end_date} • Party of {trip.party_size} • Base Currency: <strong>{trip.base_currency}</strong>
            </p>
          </div>
          <span style={{ padding: "0.3rem 0.75rem", borderRadius: "999px", border: "1px solid var(--accent)", color: "var(--accent)", fontWeight: 700 }}>
            Status: {trip.status}
          </span>
        </div>

        {error && <p role="alert" style={{ color: "var(--warn)", marginTop: "1rem" }}>{error}</p>}

        {trip.my_invite_status === "INVITED" && (
          <div style={{ marginTop: "1rem", padding: "1rem", border: "1px solid var(--accent)", borderRadius: "8px" }}>
            <p style={{ marginTop: 0 }}>You have been invited to this trip as <strong>{trip.my_role}</strong>.</p>
            <button type="button" onClick={() => respondToInvite("ACCEPTED")} style={{ marginRight: "0.5rem", padding: "0.5rem 1rem", background: "var(--ok)", color: "#000", border: "none", borderRadius: "6px", fontWeight: 700, cursor: "pointer" }}>
              Accept Invitation
            </button>
            <button type="button" onClick={() => respondToInvite("DECLINED")} style={{ padding: "0.5rem 1rem", background: "transparent", color: "var(--warn)", border: "1px solid var(--warn)", borderRadius: "6px", cursor: "pointer" }}>
              Decline
            </button>
          </div>
        )}

        {trip.my_role === "ORGANISER" && trip.my_invite_status === "ACCEPTED" && (
          <div style={{ marginTop: "1.25rem", display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
            {trip.status === "DRAFT" && (
              <button type="button" onClick={() => updateStatus("ACTIVE")} style={{ padding: "0.45rem 0.9rem", borderRadius: "6px", border: "none", background: "var(--ok)", color: "#000", fontWeight: 700, cursor: "pointer" }}>
                Activate Trip (ACTIVE)
              </button>
            )}
            {trip.status === "ACTIVE" && (
              <button type="button" onClick={() => updateStatus("COMPLETED")} style={{ padding: "0.45rem 0.9rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}>
                Mark Completed
              </button>
            )}
            {trip.status !== "ARCHIVED" && (
              <button type="button" onClick={() => updateStatus("ARCHIVED")} style={{ padding: "0.45rem 0.9rem", borderRadius: "6px", border: "1px solid var(--border)", background: "transparent", color: "var(--muted)", cursor: "pointer" }}>
                Archive Trip
              </button>
            )}
          </div>
        )}
      </section>

      {trip.my_invite_status === "ACCEPTED" && (
        <>
          <nav aria-label="Trip workspace tabs" style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
            {(
              [
                { id: "itinerary", label: "Itinerary & Schedule Validator" },
                { id: "bookings", label: "Booking Wallet & Calendar" },
                { id: "budget", label: "Multi-Currency Budget Ledger" },
                { id: "members", label: `Group Members (${members.length})` },
              ] as { id: ActiveTab; label: string }[]
            ).map((tab) => {
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  style={{
                    padding: "0.55rem 1.05rem",
                    borderRadius: "8px",
                    border: active ? "1px solid var(--accent)" : "1px solid var(--border)",
                    background: active ? "var(--accent)" : "var(--surface)",
                    color: active ? "#000" : "var(--text)",
                    fontWeight: 700,
                    cursor: "pointer",
                  }}
                >
                  {tab.label}
                </button>
              );
            })}
          </nav>

          {activeTab === "itinerary" && (
            <ItineraryPanel
              tripId={trip.id}
              startDate={trip.start_date}
              endDate={trip.end_date}
              baseCurrency={trip.base_currency}
              canEdit={canEdit}
              onItineraryChanged={() => setBudgetRefreshKey((k) => k + 1)}
            />
          )}

          {activeTab === "bookings" && (
            <BookingWalletPanel
              tripId={trip.id}
              startDate={trip.start_date}
              baseCurrency={trip.base_currency}
              canEdit={canEdit}
              onBookingChanged={() => setBudgetRefreshKey((k) => k + 1)}
            />
          )}

          {activeTab === "budget" && (
            <BudgetPanel
              tripId={trip.id}
              defaultDate={trip.start_date}
              baseCurrency={trip.base_currency}
              canEdit={canEdit}
              refreshSignal={budgetRefreshKey}
            />
          )}

          {activeTab === "members" && (
            <section aria-labelledby="members-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
              <h2 id="members-heading" style={{ marginTop: 0 }}>Group Members & Shared Preferences</h2>

              {trip.my_role === "ORGANISER" && (
                <form onSubmit={inviteMember} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", marginBottom: "1.25rem" }}>
                  <input
                    type="email"
                    required
                    placeholder="Teammate email (e.g., nayanathara.demo@tripsphere.local)"
                    value={inviteEmail}
                    onChange={(e) => setInviteEmail(e.target.value)}
                    style={{ flex: 1, minWidth: "240px", padding: "0.55rem 0.7rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
                  />
                  <select aria-label="Role" value={inviteRole} onChange={(e) => setInviteRole(e.target.value)} style={{ padding: "0.55rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}>
                    <option value="PARTICIPANT">PARTICIPANT</option>
                    <option value="ORGANISER">ORGANISER</option>
                  </select>
                  <button type="submit" style={{ padding: "0.55rem 1rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}>
                    Invite Member
                  </button>
                </form>
              )}

              <div style={{ display: "grid", gap: "0.75rem" }}>
                {members.map((m) => (
                  <div key={m.id} style={{ border: "1px solid var(--border)", borderRadius: "8px", padding: "0.85rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
                      <strong>{m.full_name} ({m.email})</strong>
                      <span style={{ color: "var(--muted)", fontSize: "0.85rem" }}>{m.member_role} • {m.invite_status}</span>
                    </div>
                    {m.shared_preferences.length > 0 ? (
                      <p style={{ margin: "0.4rem 0 0", fontSize: "0.88rem", color: "var(--accent)" }}>
                        Shared Preferences: {m.shared_preferences.map((sp) => `${sp.preference_key}: ${sp.preference_value}`).join(" | ")}
                      </p>
                    ) : (
                      <p style={{ margin: "0.4rem 0 0", fontSize: "0.85rem", color: "var(--muted)" }}>
                        No shared preferences listed (private preferences remain hidden).
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}