export type Metric = {
  key: string;
  label: string;
  short: string;
  unit: string;
  better: "lower" | "higher";
  decimals: number;
  definition: string;
  caveat: string;
};

export type MetricCell = {
  mean: number | null;
  std: number | null;
  min: number | null;
  max: number | null;
  std_models: number | null;
};

export type MethodRow = {
  scenario: string;
  method: string;
  label: string;
  kind: "baseline" | "q" | "ppo";
  n_runs: number;
  n_models: number;
  eval_seeds: number[];
  metrics: Record<string, MetricCell>;
  improvement: {
    vs_fixed_pct: Record<string, number | null>;
    vs_best_cyclic_pct: Record<string, number | null>;
    best_cyclic_baseline: string | null;
  };
  source: string;
};

export type Comparison = {
  scenario: string | null;
  scenario_label: string | null;
  scenario_note: string | null;
  scenarios: { key: string; label: string }[];
  methods: MethodRow[];
  metrics: Metric[];
};

export type Run = {
  scenario: string;
  method: string;
  label: string;
  kind: string;
  variant: string;
  train_seed: number | null;
  eval_seed: number | null;
  metrics: Record<string, number | null>;
  source_file: string;
};

export type SigRow = {
  contrast: string;
  a: string;
  b: string;
  a_label: string;
  b_label: string;
  metric: string;
  metric_label: string;
  unit: string | null;
  better: "lower" | "higher";
  scenario: string;
  n_pairs: number;
  mean_a: number | null;
  mean_b: number | null;
  diff: number | null;
  pct_change: number | null;
  t: number | null;
  p: number | null;
  cohen_dz: number | null;
  ci95_low: number | null;
  ci95_high: number | null;
  seeds: string;
  test: string;
  note: string;
  established: boolean;
  better_side: "a" | "b" | "tie" | null;
};

export type Freshness = {
  newest: string | null;
  newest_file: string | null;
  coverage_ok: boolean | null;
  detail: string | null;
};

export type OverviewCard = {
  id: string;
  title: string;
  verdict: "established" | "mixed" | "not_established" | "info";
  a: string | null;
  b: string | null;
  a_label: string | null;
  b_label: string | null;
  n_pairs: number;
  detail: string;
  stats: {
    metric: string;
    label: string;
    short: string;
    unit: string;
    better: string;
    decimals: number;
    mean_a: number | null;
    mean_b: number | null;
    pct_change: number | null;
    p?: number | null;
    ci95_low?: number | null;
    ci95_high?: number | null;
    n_pairs?: number;
    established: boolean | null;
    better_side: string | null;
  }[];
};

export type Overview = {
  study: Record<string, string>;
  evidence: {
    n_pairs: number;
    eval_seeds: number[];
    n_models: number;
    n_runs: number;
    scenario: string;
  };
  best_ppo: string | null;
  best_ppo_label: string | null;
  best_cyclic: string | null;
  best_cyclic_label: string | null;
  lead: { parts: { text: string; tone: string }[] };
  cards: OverviewCard[];
  caveats: { id: string; title: string; body: string }[];
  scenarios: { key: string; label: string }[];
  freshness: Freshness;
};

export type Learning = {
  convergence: {
    run: string;
    measure: string;
    total_agent_steps: number | null;
    agent_steps_to_90pct: number | null;
    note: string;
  }[];
  member3_convergence: {
    run: string;
    total_timesteps: number | null;
    first_ep_rew: number | null;
    final_ep_rew_last10: number | null;
    best_ep_rew: number | null;
    steps_to_90pct: string;
  }[];
  ppo_curves: {
    run: string;
    route: string;
    first: number | null;
    last: number | null;
    points: { timesteps: number; ep_rew_mean: number; elapsed_s: number | null }[];
  }[];
  q_learning: {
    episode: number | null;
    mean_waiting_time: number | null;
    total_reward: number | null;
    mean_total_stopped: number | null;
    epsilon: number | null;
    average_qtable_size: number | null;
    final_arrived: number | null;
  }[];
  training_time: {
    tag: string;
    timesteps: number | null;
    train_time_s: number | null;
    seed: string | null;
    lr: string | null;
    n_steps: string | null;
    routes: string;
    tagged: boolean;
  }[];
};

export type Cost = {
  rows: {
    technique: string;
    model: string;
    training_agent_steps: number | null;
    training_time_s: number | null;
    training_time_raw: string;
    eval_time_per_episode_s: number | null;
    eval_time_raw: string;
  }[];
};

export type Importance = {
  feature: string;
  label: string;
  group: string;
  mean_abs_shap: number | null;
};

export type ShapDistribution = {
  features: { feature: string; label: string; group: string }[];
  values: Record<string, number[]>;
  n: number;
  p_target: number[];
};

export type XaiModel = {
  tag: string;
  label: string;
  importance: Record<string, Importance[]>;
  shap_phase1?: ShapDistribution;
  shap_switch?: ShapDistribution;
  tests: {
    switch?: {
      additivity_gap: number;
      spearman_bg: number;
      spearman_seed: number;
      top_over_low: number;
    };
    phase1?: {
      additivity_gap: number;
      spearman_bg: number;
      spearman_seed: number;
      top_over_low: number;
    };
    rule_agreement?: number;
    rule_agreement_big_gap?: number;
    switch_rate?: number;
    n_real?: number;
  } | null;
  tests_txt: string | null;
};

export type Xai = {
  models: XaiModel[];
  compare_models: {
    model: string;
    label: string;
    target: string;
    target_label: string;
    share_density: number | null;
    share_queue: number | null;
    share_phase: number | null;
    switch_rate: number | null;
    rule_agreement: number | null;
    faith_ratio: number | null;
    rank_spearman_seed: number | null;
  }[];
  targets: { key: string; label: string }[];
  feature_labels: Record<string, string>;
  q_learning: {
    agents: {
      agent: number;
      fidelity: number;
      majority: number;
      depth8_fidelity: number;
      change_fidelity: number;
      low_fidelity: boolean;
      top3: { feature: string; value: number | null }[];
    }[];
    mean_fidelity: number | null;
    majority_baseline: number | null;
    caveats: string[];
    examples: {
      sim_time: number;
      from_phase: number;
      to_phase: number;
      q_values: (number | null)[];
      state_known: boolean;
      rule: string;
      agrees: boolean;
    }[];
    focus_agent: number | null;
  };
};

export type Provenance = {
  repo: {
    url: string;
    root: string;
    commit: { sha: string; short: string; ref: string | null } | null;
  };
  inventory: {
    path: string;
    suffix: string;
    rows: number | null;
    bytes: number;
    modified: string;
  }[];
  images: { count: number; bytes: number; folders: string[] };
  checks: { check: string; detail: string; result: string }[];
  tables_md: string | null;
  report_md: string | null;
  data_dictionary_md: string | null;
  freshness: Freshness;
};

const BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "";

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${BASE}${path}`, { headers: { Accept: "application/json" } });
  if (!response.ok) {
    const text = await response.text().catch(() => "");
    throw new Error(`${response.status} ${response.statusText}${text ? `: ${text.slice(0, 200)}` : ""}`);
  }
  return (await response.json()) as T;
}

export const api = {
  overview: () => get<Overview>("/api/overview"),
  comparison: (scenario?: string) =>
    get<Comparison>(`/api/comparison${scenario ? `?scenario=${encodeURIComponent(scenario)}` : ""}`),
  runs: (scenario?: string) =>
    get<{ runs: Run[]; count: number }>(`/api/runs${scenario ? `?scenario=${encodeURIComponent(scenario)}` : ""}`),
  significance: (metric?: string) =>
    get<{ rows: SigRow[]; count: number; alpha: number }>(
      `/api/significance${metric ? `?metric=${encodeURIComponent(metric)}` : ""}`,
    ),
  learning: () => get<Learning>("/api/learning"),
  cost: () => get<Cost>("/api/cost"),
  xai: () => get<Xai>("/api/xai"),
  provenance: () => get<Provenance>("/api/provenance"),
};
