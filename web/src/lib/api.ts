const getApiBase = (): string => {
  if (typeof window !== "undefined") {
    return "";
  }
  return process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
};

async function fetchApi<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${getApiBase()}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `API error: ${res.status}`);
  }
  return res.json();
}

export const api = {
  health: () => fetchApi<{ status: string }>("/api/health"),
  listConfigs: () => fetchApi<{ name: string; path: string }[]>("/api/configs"),
  getConfig: (name: string) => fetchApi<Record<string, unknown>>(`/api/configs/${name}`),
  listInputs: () =>
    fetchApi<{ name: string; size: number; connector: string; source_type: string }[]>(
      "/api/inputs"
    ),
  run: (config: string, inputs?: string[]) =>
    fetchApi<RunResponse>("/api/run", {
      method: "POST",
      body: JSON.stringify({ config, inputs }),
    }),
  explain: (config: string, field: string, inputs?: string[]) =>
    fetchApi<ExplainResponse>("/api/explain", {
      method: "POST",
      body: JSON.stringify({ config, field, inputs }),
    }),
  visualize: (config: string, inputs?: string[]) => {
    const params = new URLSearchParams({ config });
    if (inputs?.length) params.set("inputs", inputs.join(","));
    return fetchApi<VisualizeResponse>(`/api/visualize?${params}`);
  },
  benchmark: (config: string, iterations = 3, inputs?: string[]) =>
    fetchApi<BenchmarkResponse>("/api/benchmark", {
      method: "POST",
      body: JSON.stringify({ config, iterations, inputs }),
    }),
  inspect: (filename: string) =>
    fetchApi<InspectResponse>("/api/inspect", {
      method: "POST",
      body: JSON.stringify({ filename }),
    }),
  validate: (config: string) =>
    fetchApi<ValidateResponse>("/api/validate", {
      method: "POST",
      body: JSON.stringify({ config }),
    }),
  diff: (config: string, inputs?: string[]) => {
    const params = new URLSearchParams({ config });
    if (inputs?.length) params.set("inputs", inputs.join(","));
    return fetchApi<DiffResponse>(`/api/diff?${params}`);
  },
};

export interface MergeCandidate {
  value: unknown;
  source: string;
  confidence?: number;
  status?: string;
  canonical_name?: string;
  normalized?: string;
  reason?: string;
  key?: string;
}

export interface SkillDetail {
  canonical_name: string;
  contributing_sources: string[];
  agreement_count: number;
  total_sources: number;
  confidence: number;
  confidence_breakdown?: {
    cross_source_agreement?: number;
    validation_score?: number;
    normalization_success?: boolean;
    reason?: string;
  };
  normalization_history?: string[];
  category?: string;
  low_confidence?: boolean;
  low_confidence_reason?: string | null;
}

export interface MergeSummary {
  extracted: number;
  aliases_normalized: number;
  duplicates_removed: number;
  filtered: number;
  canonical_retained: number;
  unique_sources: number;
  average_confidence: number;
  highest_confidence: number;
  lowest_confidence: number;
  overall_skill_confidence: number;
}

export interface MergedResult {
  canonical_skills?: number;
  unique_skills?: number;
  canonical_links?: number;
  duplicates_removed?: number;
  label?: string;
}

export interface MergeDecision {
  field: string;
  strategy: string;
  winner_source: string | null;
  winner_value: unknown;
  reason: string;
  confidence: number;
  candidates_considered?: MergeCandidate[];
  merge_summary?: MergeSummary;
  merged_result?: MergedResult;
  skill_details?: SkillDetail[];
}

export interface PipelineSummary {
  processed: number;
  skipped: number;
  failed: number;
  warnings: number;
  average_confidence: number;
  duration_ms: number;
  normalization_count: number;
  sources_processed: string[];
  errors: string[];
  merge_decisions: MergeDecision[];
}

export interface RunResponse {
  results: Record<string, unknown>[];
  summary: PipelineSummary;
  config: string;
  inputs: string[];
}

export interface ExplainResponse {
  field: string;
  canonical_field?: string;
  value: unknown;
  explanation: string;
  winning_source?: string | null;
  alternative_sources?: { source: string; value: unknown; confidence?: number }[];
  merge_strategy?: string | null;
  normalization_applied?: string[];
  pipeline_chain?: string[];
  reason?: string;
  field_confidence?: number | null;
  merge_summary?: MergeSummary | null;
  skill_details?: SkillDetail[] | null;
  is_union_merge?: boolean;
  provenance: {
    field: string;
    value: unknown;
    source: string;
    sources?: string[];
    agreement_count?: number;
    total_sources?: number;
    method: string;
    confidence: number;
    chain?: string[];
    pipeline_chain?: string[];
    normalization_steps?: string[];
    confidence_breakdown?: {
      cross_source_agreement?: number;
      validation_score?: number;
      normalization_success?: boolean;
      reason?: string;
    };
  }[];
  overall_confidence: number;
}

export interface VisualizeResponse {
  stages: string[];
  timeline: { stage: string; status: string; details: string }[];
  merge_decisions: MergeDecision[];
  summary: PipelineSummary;
  result_preview: Record<string, unknown>;
}

export interface BenchmarkResponse {
  iterations: number;
  input_count: number;
  min_ms: number;
  max_ms: number;
  avg_ms: number;
  total_ms: number;
  times: number[];
}

export interface InspectResponse {
  filename: string;
  connector: string;
  source_type: string;
  validation_errors: string[];
  candidate_count: number;
  fields: { name: string; value: string; confidence: number }[];
  warnings: string[];
  duration_ms: number;
}

export interface ValidateResponse {
  valid: boolean;
  errors: string[];
  warnings: string[];
  validated_fields: number;
  config: string;
  checks?: { name: string; passed: boolean; detail: string }[];
  checks_passed?: number;
  checks_total?: number;
}

export interface DiffResponse {
  diff: { field: string; in_canonical: boolean; in_projected: boolean; status: string }[];
  canonical_field_count: number;
  projected_field_count: number;
}
