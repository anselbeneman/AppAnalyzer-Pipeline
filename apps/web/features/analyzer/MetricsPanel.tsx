import { Metric } from "./Metric";
import { buttonStyle, metricsGridStyle, panelHeaderWrapStyle } from "./styles";
import type { MetricsResult } from "./types";

type MetricsPanelProps = {
  loading: boolean;
  metrics: MetricsResult | null;
  onRefresh: () => void;
};

function statusSummary(metrics: MetricsResult | null) {
  if (!metrics?.tasksByStatus || !Object.keys(metrics.tasksByStatus).length) {
    return "-";
  }

  return Object.entries(metrics.tasksByStatus)
    .map(([status, total]) => `${status}: ${total}`)
    .join(", ");
}

export function MetricsPanel({ loading, metrics, onRefresh }: MetricsPanelProps) {
  return (
    <>
      <div style={panelHeaderWrapStyle}>
        <h2 style={{ margin: 0, fontSize: 18 }}>Pipeline Metrics</h2>
        <button disabled={loading} onClick={onRefresh} style={{ ...buttonStyle, background: "#334155" }}>
          Refresh Metrics
        </button>
      </div>
      <div style={metricsGridStyle}>
        <Metric label="Applications" value={String(metrics?.applicationsTotal ?? "-")} />
        <Metric label="Tasks" value={String(metrics?.tasksTotal ?? "-")} />
        <Metric label="Pending" value={String(metrics?.pendingTaskCount ?? "-")} />
        <Metric label="Completed" value={String(metrics?.completedTaskCount ?? "-")} />
        <Metric label="Broker Errors" value={String(metrics?.brokerErrorCount ?? "-")} />
        <Metric label="Attempts" value={String(metrics?.totalAttempts ?? "-")} />
        <Metric label="Average Score" value={metrics?.averageScore === null || metrics?.averageScore === undefined ? "-" : String(metrics.averageScore)} />
      </div>
      <Metric label="Tasks By Status" value={statusSummary(metrics)} />
    </>
  );
}
