import React, { useCallback, useEffect, useState } from "react";
import { apiFetch } from "../api/client";

export interface ValidationIssue {
  severity: "ERROR" | "WARNING";
  code: string;
  item_ids: string[];
  message: string;
}

export interface ItineraryValidation {
  is_valid: boolean;
  error_count: number;
  warning_count: number;
  item_count: number;
  estimated_total_by_currency: Record<string, string>;
  issues: ValidationIssue[];
}

export interface ItineraryItemData {
  id: string;
  item_type: string;
  title: string;
  location_name: string;
  start_at_utc: string;
  end_at_utc: string;
  iana_timezone: string;
  estimated_cost: string;
  currency: string;
  source_mode: string;
  notes: string;
}

export interface ItinerarySummaryData {
  id: string;
  version_number: number;
  title: string;
  status: "DRAFT" | "ACTIVE" | "ARCHIVED";
  notes: string;
  item_count: number;
}

export interface ItineraryDetailData extends ItinerarySummaryData {
  items: ItineraryItemData[];
  validation: ItineraryValidation;
}

interface ItineraryPanelProps {
  tripId: string;
  startDate: string;
  endDate: string;
  baseCurrency: string;
  canEdit: boolean;
  onItineraryChanged?: () => void;
}

const ITEM_TYPES = [
  "FLIGHT",
  "LODGING",
  "RAIL",
  "BUS",
  "CAR_RENTAL",
  "ACTIVITY",
  "TRANSFER",
  "MEAL",
];

export function ItineraryPanel({
  tripId,
  startDate,
  endDate,
  baseCurrency,
  canEdit,
  onItineraryChanged,
}: ItineraryPanelProps) {
  const [versions, setVersions] = useState<ItinerarySummaryData[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<ItineraryDetailData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // New version state
  const [newVersionTitle, setNewVersionTitle] = useState("");

  // New item form state
  const [itemType, setItemType] = useState("ACTIVITY");
  const [title, setTitle] = useState("");
  const [locationName, setLocationName] = useState("");
  const [startLocal, setStartLocal] = useState(`${startDate}T09:00`);
  const [endLocal, setEndLocal] = useState(`${startDate}T11:00`);
  const [ianaTimezone, setIanaTimezone] = useState("Asia/Colombo");
  const [estimatedCost, setEstimatedCost] = useState("0.00");
  const [currency, setCurrency] = useState(baseCurrency || "USD");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadDetail = useCallback(
    async (itineraryId: string) => {
      const d = await apiFetch<ItineraryDetailData>(
        `/api/v1/trips/${tripId}/itineraries/${itineraryId}/`
      );
      setDetail(d);
    },
    [tripId]
  );

  const loadVersions = useCallback(
    async (preferredId?: string) => {
      setLoading(true);
      setError(null);
      try {
        const list = await apiFetch<ItinerarySummaryData[]>(
          `/api/v1/trips/${tripId}/itineraries/`
        );
        setVersions(list);
        if (list.length === 0) {
          setSelectedId(null);
          setDetail(null);
        } else {
          const target =
            preferredId && list.some((v) => v.id === preferredId)
              ? preferredId
              : (list.find((v) => v.status === "ACTIVE") || list[0]).id;
          setSelectedId(target);
          await loadDetail(target);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Could not load itineraries.");
      } finally {
        setLoading(false);
      }
    },
    [tripId, loadDetail]
  );

  useEffect(() => {
    loadVersions();
  }, [loadVersions]);

  const handleSelectVersion = async (id: string) => {
    setSelectedId(id);
    setError(null);
    try {
      await loadDetail(id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to switch itinerary version.");
    }
  };

  const handleCreateVersion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newVersionTitle.trim()) return;
    setError(null);
    try {
      const created = await apiFetch<ItineraryDetailData>(
        `/api/v1/trips/${tripId}/itineraries/`,
        {
          method: "POST",
          body: JSON.stringify({ title: newVersionTitle.trim(), status: "ACTIVE" }),
        }
      );
      setNewVersionTitle("");
      await loadVersions(created.id);
      onItineraryChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create itinerary version.");
    }
  };

  const handleCloneVersion = async () => {
    if (!detail) return;
    setError(null);
    try {
      const cloned = await apiFetch<ItineraryDetailData>(
        `/api/v1/trips/${tripId}/itineraries/${detail.id}/clone/`,
        { method: "POST", body: JSON.stringify({}) }
      );
      await loadVersions(cloned.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Clone failed.");
    }
  };

  const handleActivateVersion = async () => {
    if (!detail) return;
    setError(null);
    try {
      await apiFetch<ItineraryDetailData>(
        `/api/v1/trips/${tripId}/itineraries/${detail.id}/`,
        { method: "PATCH", body: JSON.stringify({ status: "ACTIVE" }) }
      );
      await loadVersions(detail.id);
      onItineraryChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Activation failed.");
    }
  };

  const handleAddItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail) return;
    setSubmitting(true);
    setError(null);
    try {
      const startIso = new Date(startLocal).toISOString();
      const endIso = new Date(endLocal).toISOString();
      const updated = await apiFetch<ItineraryDetailData>(
        `/api/v1/trips/${tripId}/itineraries/${detail.id}/items/`,
        {
          method: "POST",
          body: JSON.stringify({
            item_type: itemType,
            title: title.trim(),
            location_name: locationName.trim(),
            start_at_utc: startIso,
            end_at_utc: endIso,
            iana_timezone: ianaTimezone.trim() || "UTC",
            estimated_cost: estimatedCost || "0.00",
            currency: (currency || baseCurrency).toUpperCase(),
            notes: notes.trim(),
          }),
        }
      );
      setDetail(updated);
      setTitle("");
      setLocationName("");
      setNotes("");
      await loadVersions(detail.id);
      onItineraryChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add itinerary segment.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteItem = async (itemId: string) => {
    if (!detail) return;
    setError(null);
    try {
      const updated = await apiFetch<ItineraryDetailData>(
        `/api/v1/trips/${tripId}/itineraries/${detail.id}/items/${itemId}/`,
        { method: "DELETE" }
      );
      setDetail(updated);
      await loadVersions(detail.id);
      onItineraryChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete segment.");
    }
  };

  if (loading && !detail) {
    return (
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <p style={{ margin: 0, color: "var(--muted)" }}>Loading itinerary builder...</p>
      </section>
    );
  }

  return (
    <div style={{ display: "grid", gap: "1.25rem" }}>
      {/* Version Switcher & Actions */}
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>Itinerary Builder & Schedule Validator</h2>
            <p style={{ margin: "0.25rem 0 0", color: "var(--muted)", fontSize: "0.9rem" }}>
              Trip window: <strong>{startDate}</strong> to <strong>{endDate}</strong> • Deterministic conflict & buffer checks
            </p>
          </div>

          {versions.length > 0 && (
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
              <select
                aria-label="Select itinerary version"
                value={selectedId || ""}
                onChange={(e) => handleSelectVersion(e.target.value)}
                style={{ padding: "0.5rem 0.7rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                {versions.map((v) => (
                  <option key={v.id} value={v.id}>
                    v{v.version_number}: {v.title} [{v.status}]
                  </option>
                ))}
              </select>

              {canEdit && detail && (
                <>
                  <button
                    type="button"
                    onClick={handleCloneVersion}
                    style={{ padding: "0.5rem 0.85rem", borderRadius: "6px", border: "1px solid var(--accent)", background: "transparent", color: "var(--accent)", fontWeight: 600, cursor: "pointer" }}
                  >
                    Clone Version
                  </button>
                  {detail.status !== "ACTIVE" && (
                    <button
                      type="button"
                      onClick={handleActivateVersion}
                      style={{ padding: "0.5rem 0.85rem", borderRadius: "6px", border: "none", background: "var(--ok)", color: "#000", fontWeight: 700, cursor: "pointer" }}
                    >
                      Set ACTIVE
                    </button>
                  )}
                </>
              )}
            </div>
          )}
        </div>

        {error && <p role="alert" style={{ color: "var(--warn)", marginTop: "0.85rem", marginBottom: 0 }}>{error}</p>}

        {canEdit && (
          <form onSubmit={handleCreateVersion} style={{ display: "flex", gap: "0.6rem", flexWrap: "wrap", marginTop: "1rem" }}>
            <input
              type="text"
              required
              placeholder="New itinerary version title (e.g., Scenic Rail Route v2)"
              value={newVersionTitle}
              onChange={(e) => setNewVersionTitle(e.target.value)}
              style={{ flex: 1, minWidth: "240px", padding: "0.5rem 0.75rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
            />
            <button
              type="submit"
              style={{ padding: "0.5rem 1rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}
            >
              + New Version
            </button>
          </form>
        )}
      </section>

      {/* Deterministic Validation Diagnostics */}
      {detail && (
        <section
          aria-label="Schedule validation report"
          style={{
            background: "var(--surface)",
            border: `1px solid ${detail.validation.is_valid ? "var(--ok)" : "var(--warn)"}`,
            borderRadius: "12px",
            padding: "1.25rem 1.5rem",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "0.75rem" }}>
              <span
                style={{
                  padding: "0.25rem 0.7rem",
                  borderRadius: "999px",
                  fontWeight: 700,
                  fontSize: "0.82rem",
                  background: detail.validation.is_valid ? "var(--ok)" : "var(--warn)",
                  color: "#000",
                }}
              >
                {detail.validation.is_valid ? "SCHEDULE VALID" : `${detail.validation.error_count} CONFLICT(S)`}
              </span>
              <span style={{ color: "var(--muted)", fontSize: "0.9rem" }}>
                {detail.validation.item_count} segment(s) • {detail.validation.warning_count} warning(s)
              </span>
            </div>

            <div style={{ fontSize: "0.9rem", color: "var(--accent)", fontWeight: 600 }}>
              Estimated Totals:{" "}
              {Object.keys(detail.validation.estimated_total_by_currency).length > 0
                ? Object.entries(detail.validation.estimated_total_by_currency)
                    .map(([cur, amt]) => `${cur} ${amt}`)
                    .join(" • ")
                : `${baseCurrency} 0.00`}
            </div>
          </div>

          {detail.validation.issues.length > 0 ? (
            <ul style={{ margin: "0.85rem 0 0", paddingLeft: "1.25rem", display: "grid", gap: "0.4rem" }}>
              {detail.validation.issues.map((issue, idx) => (
                <li
                  key={`${issue.code}-${idx}`}
                  style={{
                    color: issue.severity === "ERROR" ? "var(--warn)" : "#facc15",
                    fontSize: "0.9rem",
                  }}
                >
                  <strong>[{issue.severity} • {issue.code}]</strong> {issue.message}
                </li>
              ))}
            </ul>
          ) : (
            <p style={{ margin: "0.65rem 0 0", color: "var(--muted)", fontSize: "0.88rem" }}>
              Zero overlapping segments, valid trip date boundaries, and healthy airport/transit buffers.
            </p>
          )}
        </section>
      )}

      {/* Add Segment Form */}
      {detail && canEdit && (
        <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
          <h3 style={{ marginTop: 0, marginBottom: "0.9rem" }}>Add Schedule Segment to v{detail.version_number}</h3>
          <form onSubmit={handleAddItem} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: "0.75rem" }}>
            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              Segment Type
              <select
                value={itemType}
                onChange={(e) => setItemType(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                {ITEM_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </label>

            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              Title
              <input
                type="text"
                required
                placeholder="e.g., Nine Arches Bridge Walk"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              Location
              <input
                type="text"
                placeholder="e.g., Ella, Sri Lanka"
                value={locationName}
                onChange={(e) => setLocationName(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              Start (Local)
              <input
                type="datetime-local"
                required
                value={startLocal}
                onChange={(e) => setStartLocal(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              End (Local)
              <input
                type="datetime-local"
                required
                value={endLocal}
                onChange={(e) => setEndLocal(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              IANA Timezone
              <input
                type="text"
                required
                value={ianaTimezone}
                onChange={(e) => setIanaTimezone(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              Estimated Cost
              <input
                type="number"
                step="0.01"
                min="0"
                value={estimatedCost}
                onChange={(e) => setEstimatedCost(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.3rem", fontSize: "0.85rem" }}>
              Currency (ISO-4217)
              <input
                type="text"
                maxLength={3}
                value={currency}
                onChange={(e) => setCurrency(e.target.value.toUpperCase())}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <div style={{ display: "flex", alignItems: "flex-end" }}>
              <button
                type="submit"
                disabled={submitting}
                style={{ width: "100%", padding: "0.55rem 1rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}
              >
                {submitting ? "Adding..." : "+ Add Segment"}
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Chronological Timeline List */}
      {detail && (
        <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
          <h3 style={{ marginTop: 0 }}>Chronological Timeline ({detail.items.length})</h3>
          {detail.items.length === 0 ? (
            <p style={{ color: "var(--muted)", marginBottom: 0 }}>No segments added to this itinerary version yet.</p>
          ) : (
            <div style={{ display: "grid", gap: "0.75rem" }}>
              {detail.items.map((item) => (
                <div
                  key={item.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: "8px",
                    padding: "0.9rem 1rem",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    flexWrap: "wrap",
                    gap: "0.75rem",
                  }}
                >
                  <div>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                      <span style={{ padding: "0.18rem 0.55rem", borderRadius: "6px", background: "var(--bg)", border: "1px solid var(--accent)", color: "var(--accent)", fontSize: "0.75rem", fontWeight: 700 }}>
                        {item.item_type}
                      </span>
                      <strong>{item.title}</strong>
                      {item.location_name && <span style={{ color: "var(--muted)", fontSize: "0.88rem" }}>@ {item.location_name}</span>}
                    </div>
                    <p style={{ margin: "0.35rem 0 0", fontSize: "0.85rem", color: "var(--muted)" }}>
                      {new Date(item.start_at_utc).toLocaleString()} → {new Date(item.end_at_utc).toLocaleString()} ({item.iana_timezone}) • Est: <strong>{item.currency} {item.estimated_cost}</strong>
                    </p>
                  </div>

                  {canEdit && (
                    <button
                      type="button"
                      onClick={() => handleDeleteItem(item.id)}
                      style={{ padding: "0.4rem 0.75rem", borderRadius: "6px", border: "1px solid var(--warn)", background: "transparent", color: "var(--warn)", cursor: "pointer", fontSize: "0.82rem" }}
                    >
                      Remove
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}