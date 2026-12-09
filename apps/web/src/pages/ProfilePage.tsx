import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch } from "../api/client";
import { useAuth } from "../context/AuthContext";

interface ProfileData {
  full_name: string;
  home_airport_iata: string;
  preferred_currency: string;
  default_timezone: string;
  accessibility_notes: string;
}

interface PreferenceItem {
  id: string;
  category: string;
  preference_key: string;
  preference_value: string;
  visibility: "PRIVATE" | "SHARED";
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

export function ProfilePage() {
  const { user, logout, updateUserName } = useAuth();
  const navigate = useNavigate();

  const [profile, setProfile] = useState<ProfileData>({
    full_name: user?.full_name || "",
    home_airport_iata: "",
    preferred_currency: "USD",
    default_timezone: "UTC",
    accessibility_notes: "",
  });
  const [prefs, setPrefs] = useState<PreferenceItem[]>([]);
  const [category, setCategory] = useState("DIETARY");
  const [prefKey, setPrefKey] = useState("");
  const [prefVal, setPrefVal] = useState("");
  const [visibility, setVisibility] = useState<"PRIVATE" | "SHARED">("PRIVATE");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) {
      navigate("/login");
      return;
    }
    apiFetch<{ profile: ProfileData }>("/api/v1/profile/")
      .then((res) => setProfile(res.profile))
      .catch((err: Error) => setError(err.message));

    apiFetch<PreferenceItem[]>("/api/v1/profile/preferences/")
      .then(setPrefs)
      .catch((err: Error) => setError(err.message));
  }, [user, navigate]);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const res = await apiFetch<{ profile: ProfileData }>("/api/v1/profile/", {
        method: "PATCH",
        body: JSON.stringify(profile),
      });
      setProfile(res.profile);
      updateUserName(res.profile.full_name);
      setMessage("Profile saved successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save profile.");
    }
  };

  const addPreference = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await apiFetch<PreferenceItem>("/api/v1/profile/preferences/", {
        method: "POST",
        body: JSON.stringify({
          category,
          preference_key: prefKey,
          preference_value: prefVal,
          visibility,
        }),
      });
      setPrefs((prev) => [...prev, created]);
      setPrefKey("");
      setPrefVal("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add preference.");
    }
  };

  const deletePreference = async (id: string) => {
    try {
      await apiFetch(`/api/v1/profile/preferences/${id}/`, { method: "DELETE" });
      setPrefs((prev) => prev.filter((p) => p.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete preference.");
    }
  };

  const exportData = async () => {
    try {
      const exported = await apiFetch<Record<string, unknown>>("/api/v1/profile/export/");
      const blob = new Blob([JSON.stringify(exported, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "tripsphere-personal-data-export.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    }
  };

  const eraseAccount = async () => {
    if (!window.confirm("Are you sure? This permanently erases your profile and personal data.")) return;
    try {
      await apiFetch("/api/v1/profile/", { method: "DELETE" });
      await logout();
      navigate("/login");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Account erasure failed.");
    }
  };

  return (
    <div style={{ display: "grid", gap: "1.5rem" }}>
      <section aria-labelledby="profile-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h1 id="profile-heading" style={{ marginTop: 0 }}>Traveller Profile & Defaults</h1>
        <p style={{ color: "var(--muted)" }}>
          Email: <strong>{user?.email}</strong> • Assigned Roles: <strong>{user?.roles.join(", ")}</strong>
        </p>

        {message && <p role="status" style={{ color: "var(--ok)" }}>{message}</p>}
        {error && <p role="alert" style={{ color: "var(--warn)" }}>{error}</p>}

        <form onSubmit={saveProfile} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "1rem" }}>
          <label>
            Full Name
            <input type="text" required value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} style={inputStyle} />
          </label>
          <label>
            Home Airport (IATA)
            <input type="text" maxLength={3} value={profile.home_airport_iata} onChange={(e) => setProfile({ ...profile, home_airport_iata: e.target.value.toUpperCase() })} style={inputStyle} placeholder="CMB" />
          </label>
          <label>
            Preferred Currency (ISO-4217)
            <input type="text" maxLength={3} required value={profile.preferred_currency} onChange={(e) => setProfile({ ...profile, preferred_currency: e.target.value.toUpperCase() })} style={inputStyle} placeholder="USD" />
          </label>
          <label>
            Default IANA Timezone
            <input type="text" required value={profile.default_timezone} onChange={(e) => setProfile({ ...profile, default_timezone: e.target.value })} style={inputStyle} placeholder="Asia/Colombo" />
          </label>
          <label style={{ gridColumn: "1 / -1" }}>
            Accessibility Notes
            <input type="text" value={profile.accessibility_notes} onChange={(e) => setProfile({ ...profile, accessibility_notes: e.target.value })} style={inputStyle} placeholder="Step-free access preferred" />
          </label>
          <div>
            <button type="submit" style={{ padding: "0.6rem 1.2rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}>
              Save Profile
            </button>
          </div>
        </form>
      </section>

      <section aria-labelledby="prefs-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h2 id="prefs-heading" style={{ marginTop: 0 }}>Travel Preferences (PRIVATE vs SHARED)</h2>
        <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
          <strong>PRIVATE</strong> preferences stay hidden from group members. <strong>SHARED</strong> preferences are visible to accepted members of your trips.
        </p>

        <form onSubmit={addPreference} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: "0.75rem", marginBottom: "1rem" }}>
          <select aria-label="Category" value={category} onChange={(e) => setCategory(e.target.value)} style={inputStyle}>
            <option value="DIETARY">DIETARY</option>
            <option value="MOBILITY">MOBILITY</option>
            <option value="BUDGET_TIER">BUDGET_TIER</option>
            <option value="SEATING">SEATING</option>
            <option value="LODGING">LODGING</option>
          </select>
          <input type="text" required placeholder="Key (e.g., Diet)" value={prefKey} onChange={(e) => setPrefKey(e.target.value)} style={inputStyle} />
          <input type="text" required placeholder="Value (e.g., Vegetarian)" value={prefVal} onChange={(e) => setPrefVal(e.target.value)} style={inputStyle} />
          <select aria-label="Visibility" value={visibility} onChange={(e) => setVisibility(e.target.value as "PRIVATE" | "SHARED")} style={inputStyle}>
            <option value="PRIVATE">PRIVATE (Only Me)</option>
            <option value="SHARED">SHARED (Trip Group)</option>
          </select>
          <button type="submit" style={{ padding: "0.55rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer", marginTop: "0.25rem" }}>
            Add
          </button>
        </form>

        <ul style={{ listStyle: "none", padding: 0, display: "grid", gap: "0.5rem" }}>
          {prefs.map((p) => (
            <li key={p.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.6rem 0.85rem", border: "1px solid var(--border)", borderRadius: "8px" }}>
              <span>
                <strong>[{p.visibility}]</strong> {p.category} — {p.preference_key}: <em>{p.preference_value}</em>
              </span>
              <button type="button" onClick={() => deletePreference(p.id)} style={{ background: "transparent", border: "1px solid var(--border)", color: "var(--warn)", padding: "0.25rem 0.6rem", borderRadius: "6px", cursor: "pointer" }}>
                Remove
              </button>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="privacy-heading" style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h2 id="privacy-heading" style={{ margin: 0, fontSize: "1.1rem" }}>Data Export & Account Erasure (FR-004)</h2>
          <p style={{ margin: "0.25rem 0 0", color: "var(--muted)", fontSize: "0.9rem" }}>Download a full JSON copy of your data or permanently erase your personal details.</p>
        </div>
        <div style={{ display: "flex", gap: "0.75rem" }}>
          <button type="button" onClick={exportData} style={{ padding: "0.55rem 1rem", borderRadius: "6px", border: "1px solid var(--accent)", background: "transparent", color: "var(--accent)", fontWeight: 600, cursor: "pointer" }}>
            Download My Data (JSON)
          </button>
          <button type="button" onClick={eraseAccount} style={{ padding: "0.55rem 1rem", borderRadius: "6px", border: "1px solid var(--warn)", background: "transparent", color: "var(--warn)", fontWeight: 600, cursor: "pointer" }}>
            Erase Account
          </button>
        </div>
      </section>
    </div>
  );
}