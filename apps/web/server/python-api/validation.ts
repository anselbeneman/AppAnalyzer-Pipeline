import type { ApplicationInput } from "./types";

function requiredString(input: Record<string, unknown>, field: keyof ApplicationInput): string {
  const value = input[field];
  if (typeof value !== "string" || value.trim().length === 0) {
    throw new Error(`${field} is required`);
  }
  return value.trim();
}

function optionalIdempotencyKey(input: Record<string, unknown>): string | undefined {
  const value = input.idempotencyKey;
  if (value === undefined || value === null) {
    return undefined;
  }
  if (typeof value !== "string") {
    throw new Error("idempotencyKey must be a string");
  }

  const trimmed = value.trim();
  if (!trimmed) {
    return undefined;
  }
  if (trimmed.length < 8 || trimmed.length > 128) {
    throw new Error("idempotencyKey must be between 8 and 128 characters");
  }
  return trimmed;
}

export function validateApplicationInput(input: unknown): ApplicationInput {
  if (input === null || typeof input !== "object") {
    throw new Error("application payload must be an object");
  }

  const payload = input as Record<string, unknown>;
  const idempotencyKey = optionalIdempotencyKey(payload);
  return {
    company: requiredString(payload, "company"),
    role: requiredString(payload, "role"),
    description: requiredString(payload, "description"),
    resumeText: requiredString(payload, "resumeText"),
    ...(idempotencyKey ? { idempotencyKey } : {}),
  };
}
