import { statusBadgeStyle } from "./styles";

export function StatusBadge({ status }: { status: string }) {
  return <div style={statusBadgeStyle(status)}>{status}</div>;
}
