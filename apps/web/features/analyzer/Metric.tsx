export function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ borderBottom: "1px solid #e5e7eb", paddingBottom: 10 }}>
      <p style={{ margin: "0 0 3px", color: "#64748b", fontSize: 12, fontWeight: 800 }}>{label}</p>
      <p style={{ margin: 0, color: "#111827", overflowWrap: "anywhere" }}>{value}</p>
    </div>
  );
}
