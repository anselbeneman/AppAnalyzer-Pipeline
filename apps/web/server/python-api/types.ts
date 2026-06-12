export type ApplicationInput = {
  company: string;
  role: string;
  description: string;
  resumeText: string;
  idempotencyKey?: string;
};

export type AnalysisResponse = {
  applicationId: number;
  taskId: number;
  status: string;
  idempotentReplay: boolean;
};

export type TaskResponse = {
  id: number;
  applicationId: number;
  status: string;
  attemptCount: number;
  score: number | null;
  matchedKeywords: string[];
  summary: string | null;
  brokerError: string | null;
};

export type MetricsResponse = {
  applicationsTotal: number;
  tasksTotal: number;
  tasksByStatus: Record<string, number>;
  brokerErrorCount: number;
  pendingTaskCount: number;
  completedTaskCount: number;
  averageScore: number | null;
  totalAttempts: number;
};

export type FetchLike = typeof fetch;

export type PythonApiOptions = {
  fetchImpl?: FetchLike;
  requestId?: string | null;
};
