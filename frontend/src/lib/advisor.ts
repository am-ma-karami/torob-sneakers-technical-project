import type { SearchResult } from "../components/finder/FinderResults";
export type GroundedResponse = {
  answer: string;
  response_type: "recommendation" | "answer" | "compare" | "why_not";
  products: { product_id: number; name: string; slug: string }[];
  claims: {
    evidence_id: string;
    product_ids: number[];
    field: string;
    value: unknown;
    unit: string | null;
    text: string;
  }[];
  suggested_followups: string[];
  generation_source: "llm" | "deterministic";
};
export type AdvisorSession = {
  version: number;
  phase: "collecting" | "clarifying" | "review" | "results" | "conflict";
  messages: { role: "user" | "assistant"; content: string }[];
  question: {
    kind: string;
    text: string;
    choices: { id: string; label: string }[];
  } | null;
  conflicts: { field: string; manual: unknown; text: unknown }[];
  requirements: {
    hard_filters: Record<string, unknown>;
    preferences: Record<string, unknown>;
    unsupported_requirements: string[];
  };
  result: SearchResult | null;
  rag_response?: GroundedResponse | null;
  explanation_job_id?: string | null;
  purchase_requirements?: { kind: string; quote: string; verified: boolean }[];
  result_at: string | null;
  expires_at: string;
  turns_remaining: number;
};
export type AdvisorTurn = {
  request_id: string;
  version: number;
  action: "message" | "choice" | "confirm" | "reset";
  message?: string;
  choice?: string;
};
export type AdvisorRecovery = {
  status: "running" | "failed" | "uncertain";
  action: "new_attempt" | "reconcile" | "edit";
  operation_id: string;
  session: AdvisorSession;
};
export class AdvisorError extends Error {
  status: number;
  constructor(message: string, status: number, public recovery?: AdvisorRecovery) {
    super(message);
    this.status = status;
  }
}
export async function advisorApi(
  body?: AdvisorTurn,
  signal?: AbortSignal,
): Promise<AdvisorSession> {
  const response = await fetch(`/api/advisor/${body ? "turn" : "session"}`, {
    method: body ? "POST" : "GET",
    signal,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body
      ? JSON.stringify({ ...body, defer_explanation: true })
      : undefined,
  });
  const data = await response.json().catch(() => null);
  if (!response.ok)
    throw new AdvisorError(
      data?.error?.message ?? "ارتباط با مشاور برقرار نشد؛ دوباره تلاش کن.",
      response.status,
      data?.error?.recovery,
    );
  return data;
}
