import { describe, expect, it } from "vitest";

import { createApplication, getMetrics, getTask, PythonApiError, retryTask, validateApplicationInput } from "../server/python-api";

describe("FastAPI gateway client", () => {
  it("maps application creation response", async () => {
    const fetchImpl = async (_input: RequestInfo | URL, init?: RequestInit) => {
      expect(JSON.parse(init?.body as string)).toEqual({
        company: "Example Studio",
        role: "Full-Stack Developer",
        description: "React Node Python",
        resumeText: "React Node TypeScript FastAPI",
        idempotencyKey: "application-key-001"
      });
      return new Response(JSON.stringify({ application_id: 7, task_id: 13, status: "queued", idempotent_replay: true }), { status: 202 });
    };

    const result = await createApplication(
      {
        company: " Example Studio ",
        role: "Full-Stack Developer",
        description: "React Node Python",
        resumeText: "React Node TypeScript FastAPI",
        idempotencyKey: " application-key-001 "
      },
      fetchImpl as typeof fetch
    );

    expect(result).toEqual({ applicationId: 7, taskId: 13, status: "queued", idempotentReplay: true });
  });

  it("propagates request id to FastAPI", async () => {
    const fetchImpl = async (_input: RequestInfo | URL, init?: RequestInit) => {
      expect((init?.headers as Record<string, string>)["x-request-id"]).toBe("req-node-123");
      return new Response(JSON.stringify({ application_id: 7, task_id: 13, status: "queued", idempotent_replay: false }), { status: 202 });
    };

    await createApplication(
      {
        company: "Example Studio",
        role: "Full-Stack Developer",
        description: "React Node Python",
        resumeText: "React Node TypeScript FastAPI"
      },
      { fetchImpl: fetchImpl as typeof fetch, requestId: "req-node-123" }
    );
  });

  it("fails fast when the FastAPI request times out", async () => {
    const previousTimeout = process.env.PYTHON_API_TIMEOUT_MS;
    process.env.PYTHON_API_TIMEOUT_MS = "1";
    const fetchImpl = async (_input: RequestInfo | URL, init?: RequestInit) =>
      new Promise<Response>((_resolve, reject) => {
        (init?.signal as AbortSignal).addEventListener("abort", () => {
          reject(new DOMException("Aborted", "AbortError"));
        });
      });

    await expect(getMetrics({ fetchImpl: fetchImpl as typeof fetch })).rejects.toThrow("FastAPI request timed out");
    if (previousTimeout === undefined) {
      delete process.env.PYTHON_API_TIMEOUT_MS;
    } else {
      process.env.PYTHON_API_TIMEOUT_MS = previousTimeout;
    }
  });

  it("maps task response from snake_case to camelCase", async () => {
    const fetchImpl = async () =>
      new Response(
        JSON.stringify({
          id: 13,
          application_id: 7,
          status: "completed",
          attempt_count: 2,
          score: 85,
          matched_keywords: ["react", "fastapi"],
          summary: "Strong match",
          broker_error: null
        }),
        { status: 200 }
      );

    await expect(getTask("13", fetchImpl as typeof fetch)).resolves.toEqual({
      id: 13,
      applicationId: 7,
      status: "completed",
      attemptCount: 2,
      score: 85,
      matchedKeywords: ["react", "fastapi"],
      summary: "Strong match",
      brokerError: null
    });
  });

  it("preserves FastAPI error envelopes", async () => {
    const fetchImpl = async () =>
      new Response(
        JSON.stringify({
          error: {
            code: "not_found",
            message: "Task not found",
            request_id: "req-error-123",
            details: null
          }
        }),
        { status: 404 }
      );

    await expect(getTask("404", fetchImpl as typeof fetch)).rejects.toMatchObject({
      name: "PythonApiError",
      status: 404,
      payload: {
        code: "not_found",
        message: "Task not found",
        requestId: "req-error-123",
        details: null
      }
    } satisfies Partial<PythonApiError>);
  });

  it("rejects incomplete payloads before calling FastAPI", async () => {
    expect(() =>
      validateApplicationInput({
        company: " ",
        role: "Backend Developer",
        description: "Python",
        resumeText: "TypeScript"
      })
    ).toThrow("company is required");
  });

  it("maps retry responses", async () => {
    const fetchImpl = async (input: RequestInfo | URL, init?: RequestInit) => {
      expect(String(input)).toContain("/tasks/13/retry");
      expect(init?.method).toBe("POST");
      return new Response(
        JSON.stringify({
          id: 13,
          application_id: 7,
          status: "queued",
          attempt_count: 3,
          score: null,
          matched_keywords: [],
          summary: null,
          broker_error: "redis unavailable"
        }),
        { status: 200 }
      );
    };

    await expect(retryTask("13", fetchImpl as typeof fetch)).resolves.toEqual({
      id: 13,
      applicationId: 7,
      status: "queued",
      attemptCount: 3,
      score: null,
      matchedKeywords: [],
      summary: null,
      brokerError: "redis unavailable"
    });
  });

  it("maps metrics response from snake_case to camelCase", async () => {
    const fetchImpl = async () =>
      new Response(
        JSON.stringify({
          applications_total: 3,
          tasks_total: 4,
          tasks_by_status: { queued: 1, completed: 3 },
          broker_error_count: 1,
          pending_task_count: 1,
          completed_task_count: 3,
          average_score: 76.5,
          total_attempts: 6
        }),
        { status: 200 }
      );

    await expect(getMetrics(fetchImpl as typeof fetch)).resolves.toEqual({
      applicationsTotal: 3,
      tasksTotal: 4,
      tasksByStatus: { queued: 1, completed: 3 },
      brokerErrorCount: 1,
      pendingTaskCount: 1,
      completedTaskCount: 3,
      averageScore: 76.5,
      totalAttempts: 6
    });
  });
});
