import type { CSSProperties } from "react";

export const pageStyle: CSSProperties = {
  minHeight: "100vh",
  background: "#f7f8fb",
  color: "#111827",
  fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
  padding: "32px 20px",
};

export const shellStyle: CSSProperties = {
  maxWidth: 1120,
  margin: "0 auto",
  display: "grid",
  gap: 20,
};

export const gridStyle: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
  gap: 20,
  alignItems: "start",
};

export const panelStyle: CSSProperties = {
  background: "#ffffff",
  border: "1px solid #d8dee9",
  borderRadius: 8,
  padding: 20,
  boxShadow: "0 12px 30px rgba(15, 23, 42, 0.06)",
};

export const panelGridStyle: CSSProperties = {
  ...panelStyle,
  display: "grid",
  gap: 16,
};

export const formStyle: CSSProperties = {
  ...panelStyle,
  display: "grid",
  gap: 14,
};

export const labelStyle: CSSProperties = {
  display: "grid",
  gap: 6,
  fontSize: 13,
  fontWeight: 700,
  color: "#374151",
};

export const inputStyle: CSSProperties = {
  width: "100%",
  border: "1px solid #cbd5e1",
  borderRadius: 6,
  padding: "10px 12px",
  font: "inherit",
  color: "#111827",
  background: "#ffffff",
  boxSizing: "border-box",
};

export const textareaStyle: CSSProperties = {
  ...inputStyle,
  minHeight: 116,
  resize: "vertical",
};

export const buttonStyle: CSSProperties = {
  border: "0",
  borderRadius: 6,
  padding: "10px 14px",
  font: "inherit",
  fontWeight: 800,
  cursor: "pointer",
  color: "#ffffff",
  background: "#166534",
};

export const secondaryButtonStyle: CSSProperties = {
  ...buttonStyle,
  background: "#1d4ed8",
};

export const warningButtonStyle: CSSProperties = {
  ...buttonStyle,
  background: "#92400e",
};

export const panelHeaderStyle: CSSProperties = {
  display: "flex",
  justifyContent: "space-between",
  gap: 12,
  alignItems: "center",
};

export const panelHeaderWrapStyle: CSSProperties = {
  ...panelHeaderStyle,
  flexWrap: "wrap",
};

export const actionRowStyle: CSSProperties = {
  display: "flex",
  gap: 8,
  flexWrap: "wrap",
};

export const resultGridStyle: CSSProperties = {
  display: "grid",
  gap: 12,
};

export const metricsGridStyle: CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
  gap: 12,
};

export const errorStyle: CSSProperties = {
  margin: 0,
  color: "#b91c1c",
  fontWeight: 700,
};

export function statusColor(status?: string) {
  if (status === "completed") return "#166534";
  if (status === "failed") return "#b91c1c";
  if (status === "processing") return "#1d4ed8";
  return "#92400e";
}

export function statusBadgeStyle(status: string): CSSProperties {
  const color = statusColor(status);
  return {
    alignSelf: "start",
    border: `1px solid ${color}`,
    color,
    borderRadius: 6,
    padding: "8px 10px",
    fontWeight: 800,
    background: "#ffffff",
  };
}
