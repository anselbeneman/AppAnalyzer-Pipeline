import { apiUrl, internalHeaders } from "./config";
import { raiseForPythonApiError } from "./errors";
import { mapMetricsResponse, mapTaskResponse } from "./mappers";
import { fetchWithTimeout } from "./transport";
import type { AnalysisResponse, FetchLike, MetricsResponse, PythonApiOptions, TaskResponse } from "./types";
import { validateApplicationInput } from "./validation";

function resolveOptions(options: PythonApiOptions | FetchLike = {}): Required<PythonApiOptions> {
  if (typeof options === "function") {
    return { fetchImpl: options, requestId: null };
  }

  return { fetchImpl: options.fetchImpl ?? fetch, requestId: options.requestId ?? null };
}

export async function createApplication(input: unknown, options: PythonApiOptions | FetchLike = {}): Promise<AnalysisResponse> {
  const { fetchImpl, requestId } = resolveOptions(options);
  const validatedInput = validateApplicationInput(input);
  const response = await fetchWithTimeout(fetchImpl, apiUrl("/analyze"), {
    method: "POST",
    headers: internalHeaders(requestId),
    body: JSON.stringify(validatedInput),
  });

  await raiseForPythonApiError(response, `FastAPI analyze request failed: ${response.status}`);

  const payload = await response.json();
  return {
    applicationId: payload.application_id,
    taskId: payload.task_id,
    status: payload.status,
    idempotentReplay: Boolean(payload.idempotent_replay),
  };
}

export async function getTask(taskId: string, options: PythonApiOptions | FetchLike = {}): Promise<TaskResponse> {
  const { fetchImpl, requestId } = resolveOptions(options);
  const response = await fetchWithTimeout(fetchImpl, apiUrl(`/tasks/${taskId}`), {
    method: "GET",
    headers: internalHeaders(requestId),
  });

  await raiseForPythonApiError(response, `FastAPI task request failed: ${response.status}`);

  const payload = await response.json();
  return mapTaskResponse(payload);
}

export async function retryTask(taskId: string, options: PythonApiOptions | FetchLike = {}): Promise<TaskResponse> {
  const { fetchImpl, requestId } = resolveOptions(options);
  const response = await fetchWithTimeout(fetchImpl, apiUrl(`/tasks/${taskId}/retry`), {
    method: "POST",
    headers: internalHeaders(requestId),
  });

  await raiseForPythonApiError(response, `FastAPI retry request failed: ${response.status}`);

  const payload = await response.json();
  return mapTaskResponse(payload);
}

export async function getMetrics(options: PythonApiOptions | FetchLike = {}): Promise<MetricsResponse> {
  const { fetchImpl, requestId } = resolveOptions(options);
  const response = await fetchWithTimeout(fetchImpl, apiUrl("/metrics"), {
    method: "GET",
    headers: internalHeaders(requestId),
  });

  await raiseForPythonApiError(response, `FastAPI metrics request failed: ${response.status}`);

  const payload = await response.json();
  return mapMetricsResponse(payload);
}
