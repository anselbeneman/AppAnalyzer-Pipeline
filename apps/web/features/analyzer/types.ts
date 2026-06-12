export type FormState = {
  company: string;
  role: string;
  description: string;
  resumeText: string;
  idempotencyKey: string;
};

export type AnalysisResult = {
  applicationId: number;
  taskId: number;
  status: string;
  idempotentReplay: boolean;
};

export type TaskResult = {
  id: number;
  applicationId: number;
  status: string;
  attemptCount: number;
  score: number | null;
  matchedKeywords: string[];
  summary: string | null;
  brokerError: string | null;
};

export type MetricsResult = {
  applicationsTotal: number;
  tasksTotal: number;
  tasksByStatus: Record<string, number>;
  brokerErrorCount: number;
  pendingTaskCount: number;
  completedTaskCount: number;
  averageScore: number | null;
  totalAttempts: number;
};
