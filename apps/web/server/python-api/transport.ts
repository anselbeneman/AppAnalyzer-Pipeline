import { apiTimeoutMs } from "./config";
import type { FetchLike } from "./types";

type RequestConfig = Parameters<FetchLike>[1];

export async function fetchWithTimeout(fetchImpl: FetchLike, input: RequestInfo | URL, init: RequestConfig = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), apiTimeoutMs());

  try {
    return await fetchImpl(input, { ...init, signal: controller.signal });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      throw new Error(`FastAPI request timed out after ${apiTimeoutMs()}ms`);
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}
