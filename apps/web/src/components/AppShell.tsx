import React from "react";
import { Link } from "react-router-dom";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <header style={{ borderBottom: "1px solid var(--border)", padding: "1rem 2rem", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <strong>TripSphere</strong>
        <nav aria-label="Primary Navigation" style={{ display: "flex", gap: "1.25rem" }}>
          <Link to="/" style={{ color: "var(--accent)", textDecoration: "none" }}>System Status</Link>
          <a href="/api/docs/" target="_blank" rel="noreferrer" style={{ color: "var(--text)", textDecoration: "none" }}>API Docs</a>
        </nav>
      </header>
      <main id="main-content" tabIndex={-1} style={{ maxWidth: "960px", margin: "2rem auto", padding: "0 1.5rem" }}>
        {children}
      </main>
      <footer style={{ borderTop: "1px solid var(--border)", padding: "1rem 2rem", color: "var(--muted)", fontSize: "0.85rem", textAlign: "center" }}>
        TripSphere Local Core Baseline • All times UTC/IANA • Synthetic & Attributed Open Data
      </footer>
    </div>
  );
}