import { Metric } from "./Metric";
import { actionRowStyle, errorStyle, panelHeaderStyle, resultGridStyle, secondaryButtonStyle, warningButtonStyle } from "./styles";
import type { AnalysisResult, TaskResult } from "./types";

type ResultPanelProps = {
  analysis: AnalysisResult | null;
  error: string | null;
  loading: boolean;
  task: TaskResult | null;
  onRefresh: () => void;
  onRetry: () => void;
};

export function ResultPanel({ analysis, error, loading, task, onRefresh, onRetry }: ResultPanelProps) {
  const hasTask = Boolean(analysis?.taskId);

  return (
    <>
      <div style={panelHeaderStyle}>
        <h2 style={{ margin: 0, fontSize: 18 }}>Result</h2>
        <div style={actionRowStyle}>
          <button disabled={loading || !hasTask} onClick={onRefresh} style={secondaryButtonStyle}>
            Refresh
          </button>
          <button disabled={loading || !hasTask} onClick={onRetry} style={warningButtonStyle}>
            Retry
          </button>
        </div>
      </div>

      {error ? (
        <p style={errorStyle}>{error}</p>
      ) : (
        <div style={resultGridStyle}>
          <Metric label="Application ID" value={String(task?.applicationId ?? analysis?.applicationId ?? "-")} />
          <Metric label="Task ID" value={String(task?.id ?? analysis?.taskId ?? "-")} />
          <Metric label="Replay" value={analysis?.idempotentReplay ? "yes" : "no"} />
          <Metric label="Attempts" value={String(task?.attemptCount ?? "-")} />
          <Metric label="Score" value={task?.score === null || task?.score === undefined ? "-" : `${task.score}/100`} />
          <Metric label="Matched Keywords" value={task?.matchedKeywords.length ? task.matchedKeywords.join(", ") : "-"} />
          <Metric label="Summary" value={task?.summary ?? "-"} />
          <Metric label="Broker Error" value={task?.brokerError ?? "-"} />
        </div>
      )}
    </>
  );
}
