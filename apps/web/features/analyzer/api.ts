import type { AnalysisResult, FormState, MetricsResult, TaskResult } from "./types";

type ErrorEnvelope = {
  error?: string | { message?: string; requestId?: string };
};

async function readJson<T>(response: Response): Promise<T> {
  const payload = (await response.json()) as T & ErrorEnvelope;
  if (!response.ok) {
    if (payload.error && typeof payload.error === "object" && typeof payload.error.message === "string") {
      const suffix = payload.error.requestId ? ` (${payload.error.requestId})` : "";
      throw new Error(`${payload.error.message}${suffix}`);
    }
    throw new Error(typeof payload.error === "string" ? payload.error : `Request failed with ${response.status}`);
  }
  return payload;
}

export async function createAnalysis(form: FormState): Promise<AnalysisResult> {
  return readJson<AnalysisResult>(
    await fetch("/api/applications", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(form),
    })
  );
}

export async function loadTask(taskId: number): Promise<TaskResult> {
  return readJson<TaskResult>(await fetch(`/api/applications/${taskId}`));
}

export async function retryAnalysis(taskId: number): Promise<TaskResult> {
  return readJson<TaskResult>(await fetch(`/api/applications/${taskId}/retry`, { method: "POST" }));
}

export async function loadMetrics(): Promise<MetricsResult> {
  return readJson<MetricsResult>(await fetch("/api/metrics"));
}
