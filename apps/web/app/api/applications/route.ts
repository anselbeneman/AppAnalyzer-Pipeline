import { NextResponse } from "next/server";

import { createApplication } from "../../../server/python-api";
import { errorResponse } from "../../../server/route-errors";

export async function POST(request: Request) {
  try {
    const payload = await request.json();
    const idempotencyKey = request.headers.get("idempotency-key");
    const result = await createApplication(
      idempotencyKey && typeof payload === "object" && payload !== null && !("idempotencyKey" in payload)
        ? { ...payload, idempotencyKey }
        : payload,
      { requestId: request.headers.get("x-request-id") }
    );
    return NextResponse.json(result, { status: 202 });
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unable to create analysis task";
    const status =
      message.includes("is required") ||
      message.includes("payload must be an object") ||
      message.includes("idempotencyKey")
        ? 400
        : 502;

    return status === 400 ? NextResponse.json({ error: message }, { status }) : errorResponse(error, "Unable to create analysis task");
  }
}
