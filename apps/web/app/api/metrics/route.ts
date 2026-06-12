import { NextResponse } from "next/server";

import { getMetrics } from "../../../server/python-api";
import { errorResponse } from "../../../server/route-errors";

export async function GET(request: Request) {
  try {
    const result = await getMetrics({ requestId: request.headers.get("x-request-id") });
    return NextResponse.json(result);
  } catch (error) {
    return errorResponse(error, "Unable to load pipeline metrics");
  }
}
