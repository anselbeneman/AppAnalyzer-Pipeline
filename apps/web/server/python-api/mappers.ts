import type { MetricsResponse, TaskResponse } from "./types";

export function mapTaskResponse(payload: Record<string, unknown>): TaskResponse {
  return {
    id: Number(payload.id),
    applicationId: Number(payload.application_id),
    status: String(payload.status),
    attemptCount: Number(payload.attempt_count ?? 0),
    score: typeof payload.score === "number" ? payload.score : null,
    matchedKeywords: Array.isArray(payload.matched_keywords) ? payload.matched_keywords.map(String) : [],
    summary: typeof payload.summary === "string" ? payload.summary : null,
    brokerError: typeof payload.broker_error === "string" ? payload.broker_error : null,
  };
}

export function mapMetricsResponse(payload: Record<string, unknown>): MetricsResponse {
  const rawStatusCounts = payload.tasks_by_status;
  const tasksByStatus =
    rawStatusCounts && typeof rawStatusCounts === "object" && !Array.isArray(rawStatusCounts)
      ? Object.fromEntries(Object.entries(rawStatusCounts).map(([status, count]) => [status, Number(count)]))
      : {};

  return {
    applicationsTotal: Number(payload.applications_total ?? 0),
    tasksTotal: Number(payload.tasks_total ?? 0),
    tasksByStatus,
    brokerErrorCount: Number(payload.broker_error_count ?? 0),
    pendingTaskCount: Number(payload.pending_task_count ?? 0),
    completedTaskCount: Number(payload.completed_task_count ?? 0),
    averageScore: typeof payload.average_score === "number" ? payload.average_score : null,
    totalAttempts: Number(payload.total_attempts ?? 0),
  };
}
