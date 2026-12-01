export type Mode = "live" | "demo";

export type Provenance =
  | "local_dev"
  | "validation_val96"
  | "promotion_gate"
  | "holdout"
  | "logged_measurement"
  | "unverified_claim";

export type GovernanceStage =
  | "proposed"
  | "locally_measured"
  | "statistically_verified"
  | "lead_approved"
  | "integrated";

export type AgentStatus = "running" | "waiting" | "failed" | "completed" | "verified";

export interface AgentInfo {
  agent_id: string;
  axis: string;
  status: AgentStatus;
  raw_state: string;
  stale_heartbeat: boolean;
  heartbeat_age_s: number | null;
  current_exp_id: string | null;
  hypothesis: string;
  runtime: string;
  last_event: string;
  scorer_calls_used: number;
  container: string | null;
  source: string;
  signal_verified: boolean;
}

export interface RuntimeInfo {
  checked_at: string;
  mlx: {
    reachable: boolean;
    loaded: boolean;
    repo: string | null;
    load_seconds: number | null;
  };
  docker: {
    available: boolean;
    containers: Array<{
      name: string;
      image: string;
      state: string;
      status: string;
      command: string;
      active_exec: string[];
      is_actively_working: boolean;
    }>;
    error: string | null;
  };
  host_processes: Array<{ pid: number; etime: string; command: string; kind: string }>;
  active_worker_processes: number;
  agents: AgentInfo[];
  active_agents_count: number;
}

export interface ExperimentMetrics {
  final?: number | null;
  teds_w?: number | null;
  qa?: number | null;
  cell_f1?: number | null;
  t0?: number | null;
  t1?: number | null;
  t2?: number | null;
  t3?: number | null;
  s_per_table?: number | null;
}

export interface Experiment {
  exp_id: string;
  label?: string;
  parent_exp_id?: string | null;
  baseline_exp_id?: string | null;
  is_baseline?: boolean;
  agent_id: string;
  line?: string;
  arm?: string;
  component?: string;
  hypothesis?: string;
  error_classes?: string[];
  dataset: string;
  provenance: Provenance;
  status: AgentStatus;
  governance_stage: GovernanceStage;
  pred_dir?: string;
  patch_diff?: string;
  adr_id?: string | null;
  metrics?: ExperimentMetrics | null;
  delta_final?: number | null;
  scorer_calls_delta?: number;
  scorer_calls_total?: number;
  tokens_in?: number;
  tokens_out?: number;
  created_at?: string;
  finished_at?: string | null;
  failure_reason?: string | null;
  source?: string;
}

export interface FeedEvent {
  event_id: string;
  ts: string;
  type: string;
  agent_id: string;
  exp_id: string | null;
  source: string;
  summary: string;
  rationale: string;
  error_classes: string[];
  tids: string[];
  payload?: Record<string, unknown>;
}

export interface BlockerItem {
  kind: string;
  id: string;
  title: string;
  tid: string | null;
}

export interface ContractItem {
  name: string;
  present: boolean;
  count: number;
  purpose: string;
}

export interface OverviewResponse {
  mode: Mode;
  is_demo: boolean;
  repo_root: string;
  runtime: RuntimeInfo;
  baseline: {
    exp_id: string;
    label: string;
    dataset: string;
    provenance: Provenance;
    governance_stage: GovernanceStage;
    metrics: ExperimentMetrics;
  };
  latest_improvement: {
    exp_id: string;
    label: string;
    dataset: string;
    provenance: Provenance;
    governance_stage: GovernanceStage;
    metrics: ExperimentMetrics;
    delta_final: number | null;
  } | null;
  scorer_calls_consumed: number;
  experiment_status_counts: Record<string, number>;
  total_experiments: number;
  blockers: BlockerItem[];
  recent_experiments: Experiment[];
  recent_feed: FeedEvent[];
  contract_status: ContractItem[];
  upstream_mission_id: string | null;
}

export interface TableCell {
  r: number;
  c: number;
  rs: number;
  cs: number;
  text: string;
  tag: string;
  status: string;
  flags: string[];
  gt_text?: string | null;
  gt_rs?: number | null;
  gt_cs?: number | null;
}

export interface ErrorInspectResponse {
  mode: Mode;
  is_demo: boolean;
  dataset: string;
  tid: string;
  tier: string;
  style: string;
  has_spans: boolean;
  candidate_id: string;
  baseline_id: string | null;
  image_url: string;
  has_coords: boolean;
  coords: {
    table_bbox?: number[];
    row_edges?: number[];
    col_edges?: number[];
    cells?: Array<{ r: number; c: number; rs: number; cs: number; bbox: number[] }>;
  } | null;
  gt: { rows: number; cols: number; cells: TableCell[]; html: string };
  candidate: {
    rows: number;
    cols: number;
    cells: TableCell[];
    html: string;
    teds: number;
    teds_s: number;
    cell_f1: number;
    qa_pass: number;
    qa_total: number;
  };
  baseline: {
    rows: number;
    cols: number;
    cells: TableCell[];
    html: string;
    teds: number | null;
    teds_s: number | null;
    cell_f1: number | null;
    qa_pass: number | null;
    qa_total: number;
  } | null;
  delta_teds: number | null;
  qa_details: Array<{
    index: number;
    type: string;
    question: string;
    expected: string | number;
    pred_answer: string;
    passed: boolean;
    baseline_answer: string | null;
    baseline_passed: boolean | null;
    regression: boolean;
  }>;
  error_tags: string[];
  related_adrs: Array<{ id: string; title: string; status: string; choice: string }>;
  related_experiments: Array<{ exp_id: string; agent_id: string; hypothesis: string; status: string; delta_final: number | null }>;
}

export interface CompareResponse {
  mode: Mode;
  is_demo: boolean;
  dataset: string;
  baseline_id: string;
  candidate_id: string;
  provenance: Provenance;
  n_tables: number;
  baseline: { final: number; teds_weighted: number; teds_s_weighted: number; qa_accuracy: number; cell_f1: number; per_tier: Record<string, number> };
  candidate: { final: number; teds_weighted: number; teds_s_weighted: number; qa_accuracy: number; cell_f1: number; per_tier: Record<string, number> };
  delta_final: number;
  delta_teds_w: number;
  delta_qa: number;
  delta_cell_f1: number;
  tier_deltas: Record<string, number>;
  ci95: [number, number];
  sign_test_p: number | null;
  wins: number;
  losses: number;
  ties: number;
  negative_flips: Array<{ tid: string; tier: string; style: string; baseline_teds: number; candidate_teds: number; delta_teds: number; baseline_qa: string; candidate_qa: string; error_tags: string[] }>;
  per_table: Array<{ tid: string; tier: string; style: string; baseline_teds: number; candidate_teds: number; delta_teds: number; delta_combined: number; negative_flip: boolean; error_tags: string[] }>;
}
