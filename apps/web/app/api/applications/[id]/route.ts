import { NextResponse } from "next/server";

import { getTask } from "../../../../server/python-api";
import { errorResponse } from "../../../../server/route-errors";

export async function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  try {
    const { id } = await params;
    const result = await getTask(id, { requestId: request.headers.get("x-request-id") });
    return NextResponse.json(result);
  } catch (error) {
    return errorResponse(error, "Unable to load analysis task");
  }
}
