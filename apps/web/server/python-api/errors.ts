export type PythonApiErrorPayload = {
  code: string;
  message: string;
  requestId: string | null;
  details: unknown;
};

export class PythonApiError extends Error {
  status: number;
  payload: PythonApiErrorPayload;

  constructor(status: number, payload: PythonApiErrorPayload) {
    super(payload.message);
    this.name = "PythonApiError";
    this.status = status;
    this.payload = payload;
  }
}

function normalizeErrorPayload(payload: unknown, fallbackMessage: string): PythonApiErrorPayload {
  if (payload && typeof payload === "object" && "error" in payload) {
    const error = (payload as { error?: Record<string, unknown> }).error;
    return {
      code: typeof error?.code === "string" ? error.code : "python_api_error",
      message: typeof error?.message === "string" ? error.message : fallbackMessage,
      requestId: typeof error?.request_id === "string" ? error.request_id : null,
      details: error?.details ?? null,
    };
  }

  return {
    code: "python_api_error",
    message: fallbackMessage,
    requestId: null,
    details: payload,
  };
}

export async function raiseForPythonApiError(response: Response, fallbackMessage: string) {
  if (response.ok) return;

  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  throw new PythonApiError(response.status, normalizeErrorPayload(payload, fallbackMessage));
}
