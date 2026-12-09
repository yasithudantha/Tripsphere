import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { apiFetch } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [unreadAlerts, setUnreadAlerts] = useState<number>(0);

  useEffect(() => {
    let active = true;
    if (!user) {
      setUnreadAlerts(0);
      return;
    }
    apiFetch<{ unread_count: number }>("/api/v1/notifications/?unread_only=true")
      .then((res) => {
        if (active) setUnreadAlerts(res.unread_count ?? 0);
      })
      .catch(() => {
        if (active) setUnreadAlerts(0);
      });
    return () => {
      active = false;
    };
  }, [user, location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <header style={{ borderBottom: "1px solid var(--border)", padding: "1rem 2rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
        <Link to="/" style={{ color: "var(--text)", textDecoration: "none", fontWeight: 700, fontSize: "1.15rem" }}>
          TripSphere
        </Link>
        <nav aria-label="Primary Navigation" style={{ display: "flex", gap: "1.25rem", alignItems: "center", flexWrap: "wrap" }}>
          <Link to="/" style={{ color: "var(--text)", textDecoration: "none" }}>System Status</Link>
          {user ? (
            <>
              <Link to="/trips" style={{ color: "var(--accent)", textDecoration: "none" }}>My Trips</Link>
              <Link to="/explore" style={{ color: "var(--accent)", textDecoration: "none" }}>Explore &amp; Compare</Link>
              <Link to="/alerts" style={{ color: "var(--accent)", textDecoration: "none", display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                Alerts
                {unreadAlerts > 0 && (
                  <span
                    aria-label={`${unreadAlerts} unread alerts`}
                    style={{
                      padding: "0.1rem 0.45rem",
                      borderRadius: "999px",
                      background: "var(--warn)",
                      color: "#000",
                      fontSize: "0.75rem",
                      fontWeight: 700,
                    }}
                  >
                    {unreadAlerts}
                  </span>
                )}
              </Link>
              <Link to="/profile" style={{ color: "var(--text)", textDecoration: "none" }}>Profile ({user.full_name})</Link>
              <button
                type="button"
                onClick={handleLogout}
                style={{ background: "transparent", border: "1px solid var(--border)", color: "var(--text)", padding: "0.35rem 0.75rem", borderRadius: "6px", cursor: "pointer" }}
              >
                Sign Out
              </button>
            </>
          ) : (
            <Link to="/login" style={{ color: "var(--accent)", textDecoration: "none", fontWeight: 600 }}>
              Sign In / Register
            </Link>
          )}
          <a href="/api/docs/" target="_blank" rel="noreferrer" style={{ color: "var(--muted)", textDecoration: "none", fontSize: "0.9rem" }}>
            API Docs
          </a>
        </nav>
      </header>
      <main id="main-content" tabIndex={-1} style={{ maxWidth: "1020px", margin: "2rem auto", padding: "0 1.5rem" }}>
        {children}
      </main>
      <footer style={{ borderTop: "1px solid var(--border)", padding: "1rem 2rem", color: "var(--muted)", fontSize: "0.85rem", textAlign: "center" }}>
        TripSphere Local Core Baseline • All times UTC/IANA • Synthetic &amp; Attributed Open Data
      </footer>
    </div>
  );
}