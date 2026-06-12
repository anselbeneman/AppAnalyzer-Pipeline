import { NextResponse } from "next/server";

import { retryTask } from "../../../../../server/python-api";
import { errorResponse } from "../../../../../server/route-errors";

export async function POST(request: Request, { params }: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await params;
    const result = await retryTask(id, { requestId: request.headers.get("x-request-id") });
    return NextResponse.json(result, { status: 202 });
  } catch (error) {
    return errorResponse(error, "Unable to retry analysis task");
  }
}
