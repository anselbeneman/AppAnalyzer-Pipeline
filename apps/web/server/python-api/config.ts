export function apiUrl(path: string) {
  const baseUrl = process.env.PYTHON_API_URL ?? "http://localhost:8001";
  return `${baseUrl}${path}`;
}

export function apiTimeoutMs() {
  const parsedTimeout = Number(process.env.PYTHON_API_TIMEOUT_MS ?? 5000);
  return Number.isFinite(parsedTimeout) && parsedTimeout > 0 ? parsedTimeout : 5000;
}

export function internalHeaders(requestId?: string | null) {
  const headers: Record<string, string> = {
    "content-type": "application/json",
    "x-internal-secret": process.env.INTERNAL_API_SECRET ?? "dev-secret",
  };

  if (requestId) {
    headers["x-request-id"] = requestId;
  }

  return headers;
}
