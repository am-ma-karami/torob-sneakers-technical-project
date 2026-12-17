export type SuiteAudit = {
  cases: number;
  families: number;
  normalized_outcome_cases: number;
  rubric_criteria: number;
  independent_human_reviewed: number;
  human_review_pending: number;
  tasks: {
    task: string;
    cases: number;
    families: number;
    critical: number;
    with_explicit_gold: number;
  }[];
  examples: {
    id: string;
    title: string;
    input: Record<string, unknown>;
    expected: Record<string, unknown>;
    criteria: string[];
  }[];
};

export type EvalCase = {
  id: string;
  title: string;
  task: string;
  family: string;
  split: string;
  severity: string;
  tags: string[];
  input: Record<string, unknown>;
  expected: Record<string, unknown>;
  review_status: string;
  rubric?: {
    method: string;
    version: string;
    criteria: { id: string; description: string; expected: boolean }[];
  };
  reference?: {
    expected_output?: Record<string, unknown>;
    unavailable?: string;
    invalid?: string;
  };
};
export type EvalResult = {
  case_id: string;
  trial: number;
  status: string;
  elapsed_ms: number;
  checks: Record<string, boolean>;
  actual: Record<string, unknown>;
  usage: {
    calls: number;
    input_tokens: number;
    output_tokens: number;
    unknown_tokens: number;
  };
  reason: string | null;
};
export type EvalSummary = {
  wall_ms?: number;
  cost?: {
    amount: number | null;
    known_subtotal?: number;
    currency: string | null;
    status: string;
    unknown_calls: number;
    uncached_assumption_calls?: number;
    source?: string;
    observed_at?: string;
  };
  quality_score?: number | null;
  score_version?: string;
  target_p50_ms?: number | null;
  target_p95_ms?: number | null;
  grading_p95_ms?: number | null;
  task_scores?: Record<
    string,
    { selected: number; passed: number; score: number }
  >;
  intent_fields?: {
    micro_f1: number | null;
    tp: number;
    fp: number;
    fn: number;
  };
  retrieval?: Record<
    string,
    { samples: number; mrr_at9: number; recall_at9: number }
  >;
  gate?: string;
  coverage?: number;
  pass_rate?: number | null;
  selected_cases?: number;
  evaluated_cases?: number;
  passed_cases?: number;
  case_pass_wilson95?: [number, number] | null;
  critical_failures?: string[];
  target_errors?: string[];
  gate_reasons?: string[];
  failing_families?: string[];
  family_scores?: Record<
    string,
    { selected: number; passed: number; score: number }
  >;
  calls?: number;
  input_tokens?: number;
  output_tokens?: number;
  unknown_token_records?: number;
  p50_ms?: number | null;
  p95_ms?: number | null;
  reason?: string;
  slices?: Record<string, { total: number; passed: number; failed: number }>;
};
export type EvalRun = {
  id: string;
  status: string;
  mode: "contract" | "live";
  profile: string;
  suite_version: string;
  suite_hash: string;
  code_hash: string;
  evaluator_hash: string;
  corpus_hash: string | null;
  provenance: {
    commit: string;
    dirty: boolean | null;
    model: string;
    prompt_hash: string;
    origin: string;
    dependency_hash: string | null;
    target?: string;
    case_ids?: string[] | null;
    score_version?: string;
    baseline_id?: string | null;
  };
  repetitions: number;
  max_calls: number;
  completed: number;
  total: number;
  cancel_requested: boolean;
  summary: EvalSummary;
  created_at: string;
  started_at: string | null;
  finished_at: string | null;
};
export type EvalDetail = EvalRun & {
  buyer_review?: {
    reviewed_trials: number;
    completed_trials: number;
    metrics: Record<
      string,
      {
        success: number;
        reviewed: number;
        rate: number | null;
        disagreements: number;
      }
    >;
  };
  suite_snapshot: EvalCase[];
  results: EvalResult[];
  reviews: {
    case_id: string;
    trial: number;
    scores: {
      verdict: string;
      relevance: number;
      faithfulness: number;
      helpfulness: number;
    };
    note: string;
    updated_at: string;
  }[];
  comparison: {
    comparable: boolean;
    reasons: string[];
    baseline_id?: string;
    regressed?: string[];
    improved?: string[];
    delta_percentage_points?: number | null;
    baseline_score?: number | null;
    current_score?: number | null;
    metric_deltas?: Record<string, number | null>;
  };
};
export type EvalSuite = {
  audit?: SuiteAudit;
  version: string;
  hash: string;
  name: string;
  total: number;
  task_counts: Record<string, number>;
  split_counts: Record<string, number>;
  human_reviewed: number;
  profiles: Record<
    string,
    Record<string, { cases: number; maximum_calls: number }>
  >;
  targets?: Record<
    string,
    Record<string, Record<string, { cases: number; maximum_calls: number }>>
  >;
  current: {
    code_hash: string;
    model: string;
    prompt_hash: string;
    commit: string;
    dirty: boolean;
  };
};
