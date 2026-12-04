export type Ratio = {
  value: number | null;
  numerator: number;
  denominator: number;
};
export type Span = {
  span_id: string;
  parent_span_id: string;
  name: string;
  offset_ms: number;
  elapsed_ms: number;
  status: string;
  error_category: string | null;
};
export type Trace = {
  id: string;
  parent_trace_id: string | null;
  operation: string;
  route: string;
  http_status: number;
  outcome: string;
  elapsed_ms: number;
  started_at: string;
  source: string;
  cancelled?: boolean;
  provenance: {
    code_hash: string;
    model: string;
    prompt_hash: string;
    commit: string;
  };
  spans?: Span[];
  records?: Record<string, unknown>[];
  root_span_id?: string;
  dropped_events?: number;
  dropped_spans?: number;
  case_id?: string;
};
export type MetricDefinition = {
  key: string;
  title: string;
  formula: string;
  unit: string;
  target: number | null;
  direction?: string;
  minimum?: number;
  note: string;
};
export type CheckCase = {
  id: string;
  title: string;
  rationale: string;
  input: unknown;
  expected: unknown;
};
export type CheckRun = {
  id: string;
  created_at: string;
  current: boolean;
  suite_hash: string;
  code_hash: string;
  snapshot: { version: string; review_status: string; cases: CheckCase[] };
  results: {
    id: string;
    passed: boolean;
    checks: Record<string, boolean>;
    actual: unknown;
  }[];
  summary: {
    passed: number;
    total: number;
    score: number;
    gate: string;
    calls: number;
    scope: string;
  };
};
export type ObservabilityData = {
  version_scope: "current" | "all" | "demo";
  alerts: {
    overall: "attention" | "insufficient_data" | "ok";
    active_count: number;
    uncertain_count: number;
    delivery: string;
    checks: Record<
      string,
      {
        key: string;
        title: string;
        status: "breach" | "ok" | "insufficient_data" | "unavailable";
        minimum: number;
        numerator: number | null;
        denominator: number;
        value: number | null;
        threshold: number;
        direction: string;
        scope: string;
        action: string;
      }
    >;
  };
  items: Trace[];
  demo_traces?: Trace[];
  demo?: boolean;
  total: number;
  offset: number;
  page_size: number;
  hours: number;
  population_complete: boolean;
  summary: null | {
    request_count: number;
    cancelled_requests: number;
    stages: Record<
      string,
      {
        count: number;
        ok: number;
        errors: number;
        cancelled: number;
        unfinished: number;
        timed: number;
        p50_ms: number | null;
        p95_ms: number | null;
        error_categories: Record<string, number>;
        example_trace_id: string | null;
      }
    >;
    trace_count: number;
    requests_per_second: number;
    availability: Ratio;
    rejected: Ratio;
    retrieval_yield: Ratio;
    grounding_acceptance: Ratio;
    fallback_rate: Ratio;
    capacity_rejection: Ratio;
    trace_health: Ratio;
    token_coverage: Ratio;
    provider_success: Ratio;
    intent_acceptance: Ratio;
    graph_steps: { n: number; mean: number | null; p95: number | null };
    provider_admissions: number;
    input_tokens: number | null;
    output_tokens: number | null;
    outcome_counts: Record<string, number>;
    latency: Record<
      string,
      {
        n: number;
        p50_ms: number | null;
        p95_ms: number | null;
        assessment: string;
      }
    >;
  };
  definitions: MetricDefinition[];
  policy: {
    version: string;
    enabled: boolean;
    minimum_samples: number;
    latency_p95_ms: number;
    retention_days: number;
  };
  persistence: {
    attempted: number;
    stored: number;
    failed: number;
    scope: string;
  };
  cost: null | {
    amount: number | null;
    currency?: string;
    status: string;
    unknown_calls?: number;
    source?: string;
    observed_at?: string;
    uncached_assumption_calls?: number;
  };
  current: Trace["provenance"];
  latest_check: unknown;
  quality: Record<
    string,
    null | {
      id: string;
      score: number | null;
      gate: string;
      current_version: boolean;
      total: number;
      completed: number;
      created_at: string;
    }
  >;
};
