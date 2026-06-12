import type { FormState } from "./types";

export const initialForm: FormState = {
  company: "Example Studio",
  role: "Full-Stack Backend Developer",
  description: "We need React, Node.js, TypeScript, Python, FastAPI, Redis, Celery, PostgreSQL and Docker.",
  resumeText: "Built Django and FastAPI APIs, Node.js gateways, PostgreSQL models, Redis queues and Docker deployments.",
  idempotencyKey: "demo-application-001",
};
