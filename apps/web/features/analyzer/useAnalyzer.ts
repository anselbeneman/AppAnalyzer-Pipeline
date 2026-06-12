import { type FormEvent, useState } from "react";

import { createAnalysis, loadMetrics, loadTask, retryAnalysis } from "./api";
import { initialForm } from "./constants";
import type { AnalysisResult, FormState, MetricsResult, TaskResult } from "./types";

function errorMessage(error: unknown, fallback: string) {
  return error instanceof Error ? error.message : fallback;
}

export function useAnalyzer() {
  const [form, setForm] = useState<FormState>(initialForm);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [task, setTask] = useState<TaskResult | null>(null);
  const [metrics, setMetrics] = useState<MetricsResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const currentStatus = task?.status ?? analysis?.status ?? "idle";
  const currentTaskId = task?.id ?? analysis?.taskId;

  function updateField(field: keyof FormState, value: string) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  async function refreshTask(taskId = currentTaskId) {
    if (!taskId) return;
    setLoading(true);
    setError(null);
    try {
      setTask(await loadTask(taskId));
    } catch (err) {
      setError(errorMessage(err, "Unable to refresh task"));
    } finally {
      setLoading(false);
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setTask(null);
    try {
      const created = await createAnalysis(form);
      setAnalysis(created);
      setTask(await loadTask(created.taskId));
    } catch (err) {
      setError(errorMessage(err, "Unable to submit application"));
    } finally {
      setLoading(false);
    }
  }

  async function retry() {
    if (!currentTaskId) return;
    setLoading(true);
    setError(null);
    try {
      setTask(await retryAnalysis(currentTaskId));
    } catch (err) {
      setError(errorMessage(err, "Unable to retry task"));
    } finally {
      setLoading(false);
    }
  }

  async function refreshMetrics() {
    setLoading(true);
    setError(null);
    try {
      setMetrics(await loadMetrics());
    } catch (err) {
      setError(errorMessage(err, "Unable to refresh metrics"));
    } finally {
      setLoading(false);
    }
  }

  return {
    analysis,
    currentStatus,
    error,
    form,
    loading,
    metrics,
    task,
    refreshMetrics,
    refreshTask,
    retry,
    submit,
    updateField,
  };
}
