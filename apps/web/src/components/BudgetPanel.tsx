import React, { useCallback, useEffect, useState } from "react";
import { apiFetch } from "../api/client";

interface FxSnapshotData {
  id: string;
  source_currency: string;
  target_currency: string;
  rate: string;
  source: string;
  fetched_at_utc: string;
}

interface ExpenseEntryData {
  id: string;
  category: string;
  title: string;
  status: "PLANNED" | "COMMITTED" | "PAID";
  original_amount: string;
  original_currency: string;
  converted_amount_base: string;
  base_currency: string;
  incurred_date: string;
  notes: string;
  fx_snapshot: FxSnapshotData;
}

interface BudgetResponse {
  budget: {
    id: string;
    base_currency: string;
    total_cap: string | null;
    alert_threshold_pct: number;
    notes: string;
  };
  summary: {
    base_currency: string;
    expense_count: number;
    planned_total: string;
    committed_total: string;
    paid_total: string;
    total_tracked: string;
    itinerary_estimated_baseline: string;
    remaining_cap: string | null;
    utilization_pct: number | null;
    alert_level: "OK" | "WARNING" | "EXCEEDED" | "UNSET";
    by_category: Record<string, string>;
  };
}

interface BudgetPanelProps {
  tripId: string;
  defaultDate: string;
  baseCurrency: string;
  canEdit: boolean;
  refreshSignal?: number;
}

const CATEGORIES = [
  "TRANSPORT",
  "LODGING",
  "FOOD",
  "ACTIVITIES",
  "SHOPPING",
  "FEES",
  "OTHER",
];

const CURRENCIES = ["LKR", "USD", "EUR", "GBP", "JPY", "SGD", "AUD", "CAD", "INR", "THB", "AED"];

export function BudgetPanel({
  tripId,
  defaultDate,
  baseCurrency,
  canEdit,
  refreshSignal = 0,
}: BudgetPanelProps) {
  const [budgetData, setBudgetData] = useState<BudgetResponse | null>(null);
  const [expenses, setExpenses] = useState<ExpenseEntryData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Cap edit state
  const [capInput, setCapInput] = useState("");
  const [thresholdInput, setThresholdInput] = useState("80");

  // New expense state
  const [expTitle, setExpTitle] = useState("");
  const [expCategory, setExpCategory] = useState("FOOD");
  const [expStatus, setExpStatus] = useState<"PLANNED" | "COMMITTED" | "PAID">("PAID");
  const [expAmount, setExpAmount] = useState("");
  const [expCurrency, setExpCurrency] = useState(baseCurrency || "USD");
  const [expDate, setExpDate] = useState(defaultDate);
  const [manualFxRate, setManualFxRate] = useState("");
  const [fxPreview, setFxPreview] = useState<FxSnapshotData | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [bRes, eRes] = await Promise.all([
        apiFetch<BudgetResponse>(`/api/v1/trips/${tripId}/budget/`),
        apiFetch<ExpenseEntryData[]>(`/api/v1/trips/${tripId}/expenses/`),
      ]);
      setBudgetData(bRes);
      setExpenses(eRes);
      setCapInput(bRes.budget.total_cap ?? "");
      setThresholdInput(String(bRes.budget.alert_threshold_pct ?? 80));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load trip budget.");
    } finally {
      setLoading(false);
    }
  }, [tripId]);

  useEffect(() => {
    loadAll();
  }, [loadAll, refreshSignal]);

  const handleSaveCap = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const updated = await apiFetch<BudgetResponse>(`/api/v1/trips/${tripId}/budget/`, {
        method: "PATCH",
        body: JSON.stringify({
          total_cap: capInput.trim() === "" ? null : capInput.trim(),
          alert_threshold_pct: Number(thresholdInput) || 80,
        }),
      });
      setBudgetData(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update budget cap.");
    }
  };

  const handlePreviewFx = async () => {
    setError(null);
    try {
      const snap = await apiFetch<FxSnapshotData>(
        `/api/v1/fx/rates/?from=${encodeURIComponent(expCurrency)}&to=${encodeURIComponent(baseCurrency)}`
      );
      setFxPreview(snap);
    } catch (err) {
      setError(err instanceof Error ? err.message : "FX lookup failed.");
    }
  };

  const handleCreateExpense = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<ExpenseEntryData>(`/api/v1/trips/${tripId}/expenses/`, {
        method: "POST",
        body: JSON.stringify({
          title: expTitle.trim(),
          category: expCategory,
          status: expStatus,
          original_amount: expAmount,
          original_currency: expCurrency,
          incurred_date: expDate,
          manual_fx_rate: manualFxRate.trim() !== "" ? manualFxRate.trim() : null,
        }),
      });
      setExpTitle("");
      setExpAmount("");
      setManualFxRate("");
      setFxPreview(null);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not log expense.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteExpense = async (expenseId: string) => {
    setError(null);
    try {
      const token = localStorage.getItem("tripsphere_access_token");
      const res = await fetch(`/api/v1/trips/${tripId}/expenses/${expenseId}/`, {
        method: "DELETE",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok && res.status !== 204) {
        throw new Error(`Delete failed (${res.status})`);
      }
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete expense.");
    }
  };

  if (loading && !budgetData) {
    return (
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <p style={{ margin: 0, color: "var(--muted)" }}>Loading multi-currency budget ledger...</p>
      </section>
    );
  }

  const summary = budgetData?.summary;
  const alertColor =
    summary?.alert_level === "EXCEEDED"
      ? "var(--warn)"
      : summary?.alert_level === "WARNING"
      ? "#facc15"
      : summary?.alert_level === "OK"
      ? "var(--ok)"
      : "var(--muted)";

  return (
    <div style={{ display: "grid", gap: "1.25rem" }}>
      {/* Budget KPI Cards */}
      {summary && (
        <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
            <div>
              <h2 style={{ margin: 0 }}>Multi-Currency Budget Ledger ({summary.base_currency})</h2>
              <p style={{ margin: "0.25rem 0 0", color: "var(--muted)", fontSize: "0.9rem" }}>
                Timestamped FX snapshots lock historical conversions in {summary.base_currency}
              </p>
            </div>
            <span
              style={{
                padding: "0.3rem 0.75rem",
                borderRadius: "999px",
                border: `1px solid ${alertColor}`,
                color: alertColor,
                fontWeight: 700,
                fontSize: "0.85rem",
              }}
            >
              Alert: {summary.alert_level}
              {summary.utilization_pct !== null ? ` (${summary.utilization_pct}%)` : ""}
            </span>
          </div>

          {error && <p role="alert" style={{ color: "var(--warn)" }}>{error}</p>}

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "0.85rem" }}>
            <div style={{ border: "1px solid var(--border)", borderRadius: "8px", padding: "0.9rem" }}>
              <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>TOTAL TRACKED</div>
              <div style={{ fontSize: "1.35rem", fontWeight: 700, marginTop: "0.2rem" }}>
                {summary.base_currency} {summary.total_tracked}
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginTop: "0.25rem" }}>
                Paid {summary.paid_total} • Committed {summary.committed_total} • Planned {summary.planned_total}
              </div>
            </div>

            <div style={{ border: "1px solid var(--border)", borderRadius: "8px", padding: "0.9rem" }}>
              <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>REMAINING CAP</div>
              <div style={{ fontSize: "1.35rem", fontWeight: 700, marginTop: "0.2rem", color: alertColor }}>
                {summary.remaining_cap !== null ? `${summary.base_currency} ${summary.remaining_cap}` : "No Cap Set"}
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginTop: "0.25rem" }}>
                {summary.expense_count} expense entry(s)
              </div>
            </div>

            <div style={{ border: "1px solid var(--border)", borderRadius: "8px", padding: "0.9rem" }}>
              <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>ACTIVE ITINERARY ESTIMATE</div>
              <div style={{ fontSize: "1.35rem", fontWeight: 700, marginTop: "0.2rem", color: "var(--accent)" }}>
                {summary.base_currency} {summary.itinerary_estimated_baseline}
              </div>
              <div style={{ fontSize: "0.78rem", color: "var(--muted)", marginTop: "0.25rem" }}>
                Live M05 schedule rollup
              </div>
            </div>
          </div>

          {Object.keys(summary.by_category).length > 0 && (
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "1rem" }}>
              {Object.entries(summary.by_category).map(([cat, amt]) => (
                <span
                  key={cat}
                  style={{
                    padding: "0.25rem 0.65rem",
                    borderRadius: "6px",
                    background: "var(--bg)",
                    border: "1px solid var(--border)",
                    fontSize: "0.82rem",
                  }}
                >
                  <strong>{cat}:</strong> {summary.base_currency} {amt}
                </span>
              ))}
            </div>
          )}

          {canEdit && (
            <form onSubmit={handleSaveCap} style={{ display: "flex", gap: "0.65rem", flexWrap: "wrap", alignItems: "flex-end", marginTop: "1.1rem", paddingTop: "1rem", borderTop: "1px solid var(--border)" }}>
              <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.82rem" }}>
                Budget Cap ({summary.base_currency})
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  placeholder="e.g., 150000.00"
                  value={capInput}
                  onChange={(e) => setCapInput(e.target.value)}
                  style={{ padding: "0.45rem 0.65rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
                />
              </label>

              <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.82rem" }}>
                Alert Threshold (%)
                <input
                  type="number"
                  min="1"
                  max="100"
                  value={thresholdInput}
                  onChange={(e) => setThresholdInput(e.target.value)}
                  style={{ width: "110px", padding: "0.45rem 0.65rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
                />
              </label>

              <button
                type="submit"
                style={{ padding: "0.48rem 0.95rem", borderRadius: "6px", border: "1px solid var(--accent)", background: "transparent", color: "var(--accent)", fontWeight: 700, cursor: "pointer" }}
              >
                Update Cap
              </button>
            </form>
          )}
        </section>
      )}

      {/* Log Expense Form */}
      {canEdit && (
        <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
          <h3 style={{ marginTop: 0, marginBottom: "0.9rem" }}>Log Multi-Currency Expense</h3>
          <form onSubmit={handleCreateExpense} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "0.75rem" }}>
            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Description
              <input
                type="text"
                required
                placeholder="e.g., Ella Boutique Hotel"
                value={expTitle}
                onChange={(e) => setExpTitle(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Category
              <select
                value={expCategory}
                onChange={(e) => setExpCategory(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Status
              <select
                value={expStatus}
                onChange={(e) => setExpStatus(e.target.value as "PLANNED" | "COMMITTED" | "PAID")}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                <option value="PAID">PAID</option>
                <option value="COMMITTED">COMMITTED</option>
                <option value="PLANNED">PLANNED</option>
              </select>
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Original Amount
              <input
                type="number"
                step="0.01"
                min="0.01"
                required
                placeholder="100.00"
                value={expAmount}
                onChange={(e) => setExpAmount(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Original Currency
              <select
                value={expCurrency}
                onChange={(e) => {
                  setExpCurrency(e.target.value);
                  setFxPreview(null);
                }}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              >
                {CURRENCIES.map((cur) => (
                  <option key={cur} value={cur}>{cur}</option>
                ))}
              </select>
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Incurred Date
              <input
                type="date"
                required
                value={expDate}
                onChange={(e) => setExpDate(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <label style={{ display: "grid", gap: "0.25rem", fontSize: "0.84rem" }}>
              Manual FX Override (Optional)
              <input
                type="number"
                step="0.00000001"
                min="0.00000001"
                placeholder={`1 ${expCurrency} in ${baseCurrency}`}
                value={manualFxRate}
                onChange={(e) => setManualFxRate(e.target.value)}
                style={{ padding: "0.5rem", borderRadius: "6px", border: "1px solid var(--border)", background: "var(--bg)", color: "var(--text)" }}
              />
            </label>

            <div style={{ display: "flex", gap: "0.5rem", alignItems: "flex-end" }}>
              <button
                type="button"
                onClick={handlePreviewFx}
                style={{ padding: "0.55rem 0.75rem", borderRadius: "6px", border: "1px solid var(--border)", background: "transparent", color: "var(--text)", cursor: "pointer", fontSize: "0.84rem" }}
              >
                Preview FX
              </button>
              <button
                type="submit"
                disabled={submitting}
                style={{ flex: 1, padding: "0.55rem 0.95rem", borderRadius: "6px", border: "none", background: "var(--accent)", color: "#000", fontWeight: 700, cursor: "pointer" }}
              >
                {submitting ? "Locking..." : "+ Log Expense"}
              </button>
            </div>
          </form>

          {fxPreview && (
            <p style={{ margin: "0.75rem 0 0", fontSize: "0.86rem", color: "var(--accent)" }}>
              Live Rate Snapshot: <strong>1 {fxPreview.source_currency} = {fxPreview.rate} {fxPreview.target_currency}</strong> ({fxPreview.source})
            </p>
          )}
        </section>
      )}

      {/* Expense Ledger List */}
      <section style={{ background: "var(--surface)", border: "1px solid var(--border)", borderRadius: "12px", padding: "1.5rem" }}>
        <h3 style={{ marginTop: 0 }}>Expense Ledger ({expenses.length})</h3>
        {expenses.length === 0 ? (
          <p style={{ color: "var(--muted)", marginBottom: 0 }}>No expenses logged for this trip yet.</p>
        ) : (
          <div style={{ display: "grid", gap: "0.75rem" }}>
            {expenses.map((exp) => (
              <div
                key={exp.id}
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
                    <span style={{ padding: "0.18rem 0.5rem", borderRadius: "6px", background: "var(--bg)", border: "1px solid var(--border)", fontSize: "0.75rem", fontWeight: 700 }}>
                      {exp.category}
                    </span>
                    <span style={{ padding: "0.18rem 0.5rem", borderRadius: "6px", background: "var(--bg)", color: "var(--accent)", fontSize: "0.75rem", fontWeight: 700 }}>
                      {exp.status}
                    </span>
                    <strong>{exp.title}</strong>
                    <span style={{ color: "var(--muted)", fontSize: "0.84rem" }}>({exp.incurred_date})</span>
                  </div>
                  <p style={{ margin: "0.35rem 0 0", fontSize: "0.86rem", color: "var(--muted)" }}>
                    Original: <strong>{exp.original_currency} {exp.original_amount}</strong> → Locked Base: <strong style={{ color: "var(--text)" }}>{exp.base_currency} {exp.converted_amount_base}</strong> @ {exp.fx_snapshot.rate} ({exp.fx_snapshot.source})
                  </p>
                </div>

                {canEdit && (
                  <button
                    type="button"
                    onClick={() => handleDeleteExpense(exp.id)}
                    style={{ padding: "0.4rem 0.75rem", borderRadius: "6px", border: "1px solid var(--warn)", background: "transparent", color: "var(--warn)", cursor: "pointer", fontSize: "0.82rem" }}
                  >
                    Delete
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}