import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "../api/client";

export interface AlertItem {
  id: string;
  trip: string | null;
  trip_title: string;
  category: string;
  severity: "INFO" | "WARNING" | "CRITICAL";
  title: string;
  message: string;
  action_url: string;
  is_read: boolean;
  created_at: string;
}

interface NotificationFeedResponse {
  unread_count: number;
  evaluated_alerts?: number;
  results: AlertItem[];
}

interface NotificationPrefs {
  in_app_enabled: boolean;
  cancellation_alerts_enabled: boolean;
  schedule_conflict_alerts_enabled: boolean;
  budget_alerts_enabled: boolean;
  departure_reminders_enabled: boolean;
}

export function AlertsPage() {
  const [feed, setFeed] = useState<NotificationFeedResponse>({
    unread_count: 0,
    results: [],
  });
  const [prefs, setPrefs] = useState<NotificationPrefs | null>(null);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [listRes, prefRes] = await Promise.all([
        apiFetch<NotificationFeedResponse>(
          `/api/v1/notifications/${unreadOnly ? "?unread_only=true" : ""}`
        ),
        apiFetch<NotificationPrefs>("/api/v1/notifications/preferences/"),
      ]);
      setFeed(listRes);
      setPrefs(prefRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load alerts.");
    }
  }, [unreadOnly]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleEvaluateRules = async () => {
    setScanning(true);
    setError(null);
    try {
      const res = await apiFetch<NotificationFeedResponse>(
        "/api/v1/notifications/evaluate/",
        { method: "POST", body: JSON.stringify({}) }
      );
      setFeed(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rule evaluation failed.");
    } finally {
      setScanning(false);
    }
  };

  const handleMarkRead = async (id: string) => {
    try {
      await apiFetch(`/api/v1/notifications/${id}/`, {
        method: "PATCH",
        body: JSON.stringify({ is_read: true }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not mark alert read.");
    }
  };

  const handleDismiss = async (id: string) => {
    try {
      await apiFetch(`/api/v1/notifications/${id}/`, {
        method: "PATCH",
        body: JSON.stringify({ is_dismissed: true }),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not dismiss alert.");
    }
  };

  const handleMarkAllRead = async () => {
    try {
      await apiFetch("/api/v1/notifications/mark-all-read/", {
        method: "POST",
        body: JSON.stringify({}),
      });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Mark-all-read failed.");
    }
  };

  const togglePref = async (key: keyof NotificationPrefs) => {
    if (!prefs) return;
    try {
      const updated = await apiFetch<NotificationPrefs>(
        "/api/v1/notifications/preferences/",
        {
          method: "PATCH",
          body: JSON.stringify({ [key]: !prefs[key] }),
        }
      );
      setPrefs(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update preference.");
    }
  };

  const severityColor = (sev: AlertItem["severity"]) => {
    if (sev === "CRITICAL") return "var(--warn)";
    if (sev === "WARNING") return "#facc15";
    return "var(--accent)";
  };

  return (
    <div style={{ display: "grid", gap: "1.5rem" }}>
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
          <div>
            <h1 style={{ margin: 0 }}>Proactive Alerts & Notification Center</h1>
            <p style={{ margin: "0.25rem 0 0", color: "var(--muted)" }}>
              Rule-driven checks across M05 schedules, M06 cancellation deadlines, and M07 budget caps ({feed.unread_count} unread)
            </p>
          </div>

          <div style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap" }}>
            <button
              type="button"
              onClick={handleEvaluateRules}
              disabled={scanning}
              style={{ padding: "0.5rem 0.95rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}
            >
              {scanning ? "Scanning Trips..." : "Run Alert Scan"}
            </button>
            <button
              type="button"
              onClick={handleMarkAllRead}
              style={{ padding: "0.5rem 0.85rem", borderRadius: "6px", border: "1px solid var(--border)", background: "transparent", color: "var(--text)", cursor: "pointer" }}
            >
              Mark All Read
            </button>
          </div>
        </div>

        {error && <p role="alert" style={{ color: "var(--warn)", marginTop: "0.85rem" }}>{error}</p>}

        <div style={{ marginTop: "1rem", display: "flex", gap: "1rem", alignItems: "center" }}>
          <label style={{ display: "flex", alignItems: "center", gap: "0.45rem", fontSize: "0.88rem", cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={unreadOnly}
              onChange={(e) => setUnreadOnly(e.target.checked)}
            />
            Show unread alerts only
          </label>
        </div>
      </section>

      {/* Alert Feed */}
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h2 style={{ marginTop: 0 }}>Active Alerts ({feed.results.length})</h2>
        {feed.results.length === 0 ? (
          <p style={{ color: "var(--muted)", marginBottom: 0 }}>
            No active alerts. Click <strong>Run Alert Scan</strong> to evaluate upcoming deadlines, schedule conflicts, and budget thresholds.
          </p>
        ) : (
          <div style={{ display: "grid", gap: "0.85rem" }}>
            {feed.results.map((item) => {
              const color = severityColor(item.severity);
              return (
                <div
                  key={item.id}
                  style={{
                    border: `1px solid ${item.is_read ? "var(--border)" : color}`,
                    borderRadius: "8px",
                    padding: "1rem",
                    opacity: item.is_read ? 0.8 : 1,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    flexWrap: "wrap",
                    gap: "0.75rem",
                  }}
                >
                  <div style={{ display: "grid", gap: "0.3rem", flex: 1, minWidth: "240px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                      <span style={{ padding: "0.18rem 0.55rem", borderRadius: "999px", border: `1px solid ${color}`, color, fontSize: "0.75rem", fontWeight: 700 }}>
                        {item.severity} • {item.category}
                      </span>
                      <strong>{item.title}</strong>
                      {!item.is_read && (
                        <span style={{ padding: "0.12rem 0.45rem", borderRadius: "4px", background: "var(--accent)", color: "#000", fontSize: "0.7rem", fontWeight: 700 }}>
                          NEW
                        </span>
                      )}
                    </div>
                    <p style={{ margin: 0, fontSize: "0.9rem", color: "var(--muted)" }}>{item.message}</p>
                    {item.action_url && (
                      <Link to={item.action_url} style={{ color: "var(--accent)", fontSize: "0.85rem", textDecoration: "none", fontWeight: 600 }}>
                        Open Trip Workspace →
                      </Link>
                    )}
                  </div>

                  <div style={{ display: "flex", gap: "0.5rem" }}>
                    {!item.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkRead(item.id)}
                        style={{ padding: "0.4rem 0.7rem", borderRadius: "6px", border: "1px solid var(--border)", background: "transparent", color: "var(--text)", cursor: "pointer", fontSize: "0.82rem" }}
                      >
                        Mark Read
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => handleDismiss(item.id)}
                      style={{ padding: "0.4rem 0.7rem", borderRadius: "6px", border: "1px solid var(--warn)", background: "transparent", color: "var(--warn)", cursor: "pointer", fontSize: "0.82rem" }}
                    >
                      Dismiss
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Rule Preferences */}
      {prefs && (
        <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
          <h2 style={{ marginTop: 0 }}>Alert Rule Preferences</h2>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))", gap: "0.75rem" }}>
            {(
              [
                ["in_app_enabled", "Enable In-App Alert Engine"],
                ["cancellation_alerts_enabled", "24h Free-Cancellation & Hold Alerts"],
                ["schedule_conflict_alerts_enabled", "Itinerary Schedule Conflict Alerts"],
                ["budget_alerts_enabled", "Budget Threshold & Cap Overrun Alerts"],
                ["departure_reminders_enabled", "48h Departure & Check-In Reminders"],
              ] as [keyof NotificationPrefs, string][]
            ).map(([key, label]) => (
              <label
                key={key}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  border: "1px solid var(--border)",
                  borderRadius: "8px",
                  padding: "0.75rem",
                  cursor: "pointer",
                  fontSize: "0.88rem",
                }}
              >
                <input
                  type="checkbox"
                  checked={Boolean(prefs[key])}
                  onChange={() => togglePref(key)}
                />
                {label}
              </label>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}