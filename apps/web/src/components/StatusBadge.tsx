interface StatusBadgeProps {
  label: string;
  healthy: boolean;
}

export function StatusBadge({ label, healthy }: StatusBadgeProps) {
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.4rem",
        padding: "0.25rem 0.65rem",
        borderRadius: "999px",
        fontSize: "0.85rem",
        fontWeight: 600,
        border: `1px solid ${healthy ? "var(--ok)" : "var(--warn)"}`,
        color: healthy ? "var(--ok)" : "var(--warn)"
      }}
    >
      <span aria-hidden="true">{healthy ? "[OK]" : "[!]"}</span>
      <span>{label}</span>
    </span>
  );
}