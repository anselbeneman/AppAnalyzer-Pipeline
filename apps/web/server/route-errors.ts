import { NextResponse } from "next/server";

import { PythonApiError } from "./python-api";

export function errorResponse(error: unknown, fallbackMessage: string) {
  if (error instanceof PythonApiError) {
    return NextResponse.json({ error: error.payload }, { status: error.status });
  }

  return NextResponse.json({ error: error instanceof Error ? error.message : fallbackMessage }, { status: 502 });
}
