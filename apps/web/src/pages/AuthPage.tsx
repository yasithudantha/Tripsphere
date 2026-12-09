import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const inputStyle: React.CSSProperties = {
  width: "100%",
  padding: "0.6rem 0.75rem",
  borderRadius: "6px",
  border: "1px solid var(--border)",
  background: "var(--bg)",
  color: "var(--text)",
  marginTop: "0.3rem",
};

export function AuthPage() {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, fullName, password);
      }
      navigate("/trips");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section aria-labelledby="auth-heading" style={{ maxWidth: "440px", margin: "0 auto", background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1.25rem" }}>
        <button
          type="button"
          onClick={() => setMode("login")}
          style={{ flex: 1, padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: mode === "login" ? "var(--accent)" : "transparent", color: mode === "login" ? "#000" : "var(--text)", fontWeight: 600, cursor: "pointer" }}
        >
          Sign In
        </button>
        <button
          type="button"
          onClick={() => setMode("register")}
          style={{ flex: 1, padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: mode === "register" ? "var(--accent)" : "transparent", color: mode === "register" ? "#000" : "var(--text)", fontWeight: 600, cursor: "pointer" }}
        >
          Create Account
        </button>
      </div>

      <h1 id="auth-heading" style={{ marginTop: 0, fontSize: "1.35rem" }}>
        {mode === "login" ? "Sign in to TripSphere" : "Create a TripSphere Account"}
      </h1>

      {error && (
        <p role="alert" style={{ color: "var(--warn)", background: "rgba(245,158,11,0.12)", padding: "0.65rem", borderRadius: "6px" }}>
          {error}
        </p>
      )}

      <form onSubmit={handleSubmit} style={{ display: "grid", gap: "1rem" }}>
        {mode === "register" && (
          <label>
            Full Name
            <input type="text" required minLength={2} value={fullName} onChange={(e) => setFullName(e.target.value)} style={inputStyle} placeholder="Yasith Demo" />
          </label>
        )}
        <label>
          Email Address
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} style={inputStyle} placeholder="yasith.demo@tripsphere.local" />
        </label>
        <label>
          Password
          <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} style={inputStyle} placeholder="Minimum 8 characters" />
        </label>
        <button
          type="submit"
          disabled={loading}
          style={{ padding: "0.7rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}
        >
          {loading ? "Please wait..." : mode === "login" ? "Sign In" : "Register"}
        </button>
      </form>
    </section>
  );
}