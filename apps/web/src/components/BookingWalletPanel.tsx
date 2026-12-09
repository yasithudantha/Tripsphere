import React, { useCallback, useEffect, useState } from "react";
import { apiFetch } from "../api/client";

export interface PolicyEvaluation {
  cancellation_window_status: string;
  hours_until_cancellation_deadline: number | null;
  hours_until_start: number;
  is_cancellable_free: boolean;
}

export interface BookingRecordData {
  id: string;
  trip: string;
  booking_type: string;
  title: string;
  provider_name: string;
  confirmation_code: string;
  status: "HOLD" | "CONFIRMED" | "TICKETED" | "CANCELLED" | "COMPLETED";
  location_name: string;
  start_at_utc: string;
  end_at_utc: string;
  iana_timezone: string;
  total_amount: string;
  currency: string;
  refundability: "FULL_REFUND" | "PARTIAL_REFUND" | "NON_REFUNDABLE";
  cancellation_deadline_utc: string | null;
  cancellation_policy_summary: string;
  voucher_url: string;
  notes: string;
  linked_expense: string | null;
  policy_evaluation: PolicyEvaluation;
}

interface BookingWalletPanelProps {
  tripId: string;
  startDate: string;
  baseCurrency: string;
  canEdit: boolean;
  onBookingChanged?: () => void;
}

const BOOKING_TYPES = [
  "FLIGHT",
  "LODGING",
  "RAIL",
  "BUS",
  "CAR_RENTAL",
  "ACTIVITY",
  "TRANSFER",
  "INSURANCE",
  "OTHER",
];

const BOOKING_STATUSES: BookingRecordData["status"][] = [
  "HOLD",
  "CONFIRMED",
  "TICKETED",
  "CANCELLED",
  "COMPLETED",
];

export function BookingWalletPanel({
  tripId,
  startDate,
  baseCurrency,
  canEdit,
  onBookingChanged,
}: BookingWalletPanelProps) {
  const [bookings, setBookings] = useState<BookingRecordData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [downloadingIcs, setDownloadingIcs] = useState(false);

  // Create booking form state
  const [bookingType, setBookingType] = useState("LODGING");
  const [title, setTitle] = useState("");
  const [providerName, setProviderName] = useState("");
  const [confirmationCode, setConfirmationCode] = useState("");
  const [status, setStatus] = useState<BookingRecordData["status"]>("CONFIRMED");
  const [locationName, setLocationName] = useState("");
  const [startLocal, setStartLocal] = useState(`${startDate}T14:00`);
  const [endLocal, setEndLocal] = useState(`${startDate}T18:00`);
  const [ianaTimezone, setIanaTimezone] = useState("Asia/Colombo");
  const [totalAmount, setTotalAmount] = useState("0.00");
  const [currency, setCurrency] = useState(baseCurrency || "USD");
  const [refundability, setRefundability] =
    useState<BookingRecordData["refundability"]>("FULL_REFUND");
  const [cancelDeadlineLocal, setCancelDeadlineLocal] = useState("");
  const [syncToBudget, setSyncToBudget] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const loadBookings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await apiFetch<BookingRecordData[]>(
        `/api/v1/trips/${tripId}/bookings/`
      );
      setBookings(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load bookings.");
    } finally {
      setLoading(false);
    }
  }, [tripId]);

  useEffect(() => {
    loadBookings();
  }, [loadBookings]);

  const handleDownloadIcs = async () => {
    setDownloadingIcs(true);
    setError(null);
    try {
      const token = localStorage.getItem("tripsphere_access_token");
      const res = await fetch(`/api/v1/trips/${tripId}/calendar.ics`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) {
        throw new Error(`Calendar export failed (${res.status})`);
      }
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `tripsphere-${tripId}.ics`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not export .ics calendar.");
    } finally {
      setDownloadingIcs(false);
    }
  };

  const handleCreateBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<BookingRecordData>(`/api/v1/trips/${tripId}/bookings/`, {
        method: "POST",
        body: JSON.stringify({
          booking_type: bookingType,
          title: title.trim(),
          provider_name: providerName.trim(),
          confirmation_code: confirmationCode.trim(),
          status,
          location_name: locationName.trim(),
          start_at_utc: new Date(startLocal).toISOString(),
          end_at_utc: new Date(endLocal).toISOString(),
          iana_timezone: ianaTimezone.trim() || "UTC",
          total_amount: totalAmount || "0.00",
          currency: (currency || baseCurrency).toUpperCase(),
          refundability,
          cancellation_deadline_utc: cancelDeadlineLocal
            ? new Date(cancelDeadlineLocal).toISOString()
            : null,
          sync_to_budget: syncToBudget,
        }),
      });
      setTitle("");
      setProviderName("");
      setConfirmationCode("");
      setLocationName("");
      setCancelDeadlineLocal("");
      await loadBookings();
      onBookingChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save booking.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleStatusChange = async (
    bookingId: string,
    nextStatus: BookingRecordData["status"]
  ) => {
    setError(null);
    try {
      await apiFetch<BookingRecordData>(
        `/api/v1/trips/${tripId}/bookings/${bookingId}/`,
        {
          method: "PATCH",
          body: JSON.stringify({ status: nextStatus }),
        }
      );
      await loadBookings();
      onBookingChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Status update failed.");
    }
  };

  const handleDeleteBooking = async (bookingId: string) => {
    setError(null);
    try {
      const token = localStorage.getItem("tripsphere_access_token");
      const res = await fetch(`/api/v1/trips/${tripId}/bookings/${bookingId}/`, {
        method: "DELETE",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok && res.status !== 204) {
        throw new Error(`Delete failed (${res.status})`);
      }
      await loadBookings();
      onBookingChanged?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete booking.");
    }
  };

  const windowBadgeColor = (statusCode: string) => {
    if (statusCode === "EXPIRING_SOON" || statusCode === "DEADLINE_PASSED") {
      return "var(--warn)";
    }
    if (statusCode === "FREE_CANCELLATION_OPEN") {
      return "var(--ok)";
    }
    return "var(--muted)";
  };

  if (loading && bookings.length === 0) {
    return (
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <p style={{ margin: 0, color: "var(--muted)" }}>Loading booking wallet...</p>
      </section>
    );
  }

  return (
    <div style={{ display: "grid", gap: "1.25rem" }}>
      {/* Header & RFC 5545 Calendar Export */}
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem" }}>
          <div>
            <h2 style={{ margin: 0 }}>Booking Wallet & Cancellation Policy Tracker</h2>
            <p style={{ margin: "0.25rem 0 0", color: "var(--muted)", fontSize: "0.9rem" }}>
              Track PNRs, free-cancellation cutoffs, M07 budget sync, and RFC 5545 calendar exports
            </p>
          </div>

          <button
            type="button"
            onClick={handleDownloadIcs}
            disabled={downloadingIcs}
            style={{
              padding: "0.55rem 1rem",
              borderRadius: "8px",
              border: "1px solid var(--accent)",
              background: "transparent",
              color: "var(--accent)",
              fontWeight: 700,
              cursor: "pointer",
            }}
          >
            {downloadingIcs ? "Exporting..." : "Download Calendar (.ics)"}
          </button>
        </div>

        {error && <p role="alert" style={{ color: "var(--warn)", marginTop: "0.85rem", marginBottom: 0 }}>{error}</p>}
      </section>

      {/* Add Booking Form */}
      {canEdit && (
        <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
          <h3 style={{ marginTop: 0, marginBottom: "0.9rem" }}>Add Reservation / Voucher</h3>
          <form onSubmit={handleCreateBooking} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(195px, 1fr))", gap: "0.75rem" }}>
            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Type
              <select
                value={bookingType}
                onChange={(e) => setBookingType(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                {BOOKING_TYPES.map((t) => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Reservation Title
              <input
                type="text"
                required
                placeholder="e.g., Kandy-Ella First Class Seat"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Provider
              <input
                type="text"
                placeholder="e.g., Sri Lanka Railways"
                value={providerName}
                onChange={(e) => setProviderName(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              PNR / Confirmation Code
              <input
                type="text"
                placeholder="e.g., PNR-84920"
                value={confirmationCode}
                onChange={(e) => setConfirmationCode(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Status
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as BookingRecordData["status"])}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                {BOOKING_STATUSES.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Location
              <input
                type="text"
                placeholder="e.g., Kandy Station"
                value={locationName}
                onChange={(e) => setLocationName(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Start (Local)
              <input
                type="datetime-local"
                required
                value={startLocal}
                onChange={(e) => setStartLocal(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              End (Local)
              <input
                type="datetime-local"
                required
                value={endLocal}
                onChange={(e) => setEndLocal(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              IANA Timezone
              <input
                type="text"
                value={ianaTimezone}
                onChange={(e) => setIanaTimezone(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Total Amount
              <input
                type="number"
                step="0.01"
                min="0"
                value={totalAmount}
                onChange={(e) => setTotalAmount(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Currency
              <input
                type="text"
                maxLength={3}
                value={currency}
                onChange={(e) => setCurrency(e.target.value.toUpperCase())}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Refundability
              <select
                value={refundability}
                onChange={(e) =>
                  setRefundability(e.target.value as BookingRecordData["refundability"])
                }
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                <option value="FULL_REFUND">FULL_REFUND</option>
                <option value="PARTIAL_REFUND">PARTIAL_REFUND</option>
                <option value="NON_REFUNDABLE">NON_REFUNDABLE</option>
              </select>
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Free-Cancel Deadline (Optional)
              <input
                type="datetime-local"
                value={cancelDeadlineLocal}
                onChange={(e) => setCancelDeadlineLocal(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.85rem", paddingTop: "1.1rem" }}>
              <input
                type="checkbox"
                checked={syncToBudget}
                onChange={(e) => setSyncToBudget(e.target.checked)}
              />
              Sync to Budget Ledger (M07)
            </label>

            <div style={{ display: "flex", alignItems: "flex-end" }}>
              <button
                type="submit"
                disabled={submitting}
                style={{ width: "100%", padding: "0.55rem 1rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}
              >
                {submitting ? "Saving..." : "+ Add Booking"}
              </button>
            </div>
          </form>
        </section>
      )}

      {/* Wallet List */}
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h3 style={{ marginTop: 0 }}>Saved Bookings & Vouchers ({bookings.length})</h3>
        {bookings.length === 0 ? (
          <p style={{ color: "var(--muted)", marginBottom: 0 }}>No bookings recorded for this trip yet.</p>
        ) : (
          <div style={{ display: "grid", gap: "0.85rem" }}>
            {bookings.map((b) => {
              const policyColor = windowBadgeColor(
                b.policy_evaluation.cancellation_window_status
              );
              return (
                <div
                  key={b.id}
                  style={{
                    border: "1px solid var(--border)",
                    borderRadius: "8px",
                    padding: "1rem",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "flex-start",
                    flexWrap: "wrap",
                    gap: "0.85rem",
                  }}
                >
                  <div style={{ display: "grid", gap: "0.35rem" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                      <span style={{ padding: "0.18rem 0.5rem", borderRadius: "6px", background: "var(--bg)", border: "1px solid var(--accent)", color: "var(--accent)", fontSize: "0.75rem", fontWeight: 700 }}>
                        {b.booking_type}
                      </span>
                      <strong>{b.title}</strong>
                      {b.confirmation_code && (
                        <span style={{ padding: "0.18rem 0.5rem", borderRadius: "6px", background: "var(--bg)", border: "1px solid var(--border)", fontFamily: "monospace", fontSize: "0.8rem" }}>
                          PNR: {b.confirmation_code}
                        </span>
                      )}
                      <span style={{ padding: "0.18rem 0.55rem", borderRadius: "999px", border: `1px solid ${policyColor}`, color: policyColor, fontSize: "0.75rem", fontWeight: 700 }}>
                        {b.policy_evaluation.cancellation_window_status}
                        {b.policy_evaluation.hours_until_cancellation_deadline !== null
                          ? ` (${b.policy_evaluation.hours_until_cancellation_deadline}h)`
                          : ""}
                      </span>
                      {b.linked_expense && (
                        <span style={{ padding: "0.18rem 0.5rem", borderRadius: "6px", background: "var(--bg)", color: "var(--ok)", fontSize: "0.75rem", fontWeight: 700 }}>
                          Synced to M07
                        </span>
                      )}
                    </div>

                    <p style={{ margin: 0, fontSize: "0.86rem", color: "var(--muted)" }}>
                      {new Date(b.start_at_utc).toLocaleString()} → {new Date(b.end_at_utc).toLocaleString()} ({b.iana_timezone})
                      {b.provider_name ? ` • Provider: ${b.provider_name}` : ""}
                      {b.location_name ? ` • ${b.location_name}` : ""}
                    </p>

                    <p style={{ margin: 0, fontSize: "0.86rem" }}>
                      Amount: <strong>{b.currency} {b.total_amount}</strong> • Refundability: <strong>{b.refundability}</strong>
                    </p>
                  </div>

                  {canEdit && (
                    <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                      <select
                        aria-label={`Status for ${b.title}`}
                        value={b.status}
                        onChange={(e) =>
                          handleStatusChange(
                            b.id,
                            e.target.value as BookingRecordData["status"]
                          )
                        }
                        style={{ padding: "0.4rem 0.55rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)", fontSize: "0.82rem" }}
                      >
                        {BOOKING_STATUSES.map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>

                      <button
                        type="button"
                        onClick={() => handleDeleteBooking(b.id)}
                        style={{ padding: "0.4rem 0.7rem", borderRadius: "6px", border: "1px solid var(--warn)", background: "transparent", color: "var(--warn)", cursor: "pointer", fontSize: "0.82rem" }}
                      >
                        Remove
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}