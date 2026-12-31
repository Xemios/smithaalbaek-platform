/** Same-origin `/api/*` contract exposed by the ops-hub-api (FastAPI + PostgreSQL). */

export type Id = string | number;

export type SearchMode = 'hybrid' | 'lexical' | 'vector';

export interface ServiceHealth {
  name: string;
  url: string;
  status: string;
  latency_ms: number | null;
}

export interface TelemetryDatabase {
  engine: string;
  version: string;
  pgvector_enabled: boolean;
  schema_revision: string;
  tables: {
    knowledge_chunks: number;
    webhook_deliveries: number;
    automation_runs: number;
  };
}

export interface TelemetryMetrics {
  total_requests: number;
  rag_queries_total: number;
  webhooks_processed_total: number;
  webhooks_deduplicated_total: number;
  dlq_pending_count: number;
  dlq_replayed_total: number;
  avg_rag_latency_ms: number;
}

export interface AutomationRun {
  id: Id;
  workflow: string;
  status: string;
  duration_ms: number;
  summary: string;
  created_at: string;
}

export interface TelemetrySummary {
  generated_at: string;
  database: TelemetryDatabase;
  services: ServiceHealth[];
  metrics: TelemetryMetrics;
  recent_runs: AutomationRun[];
}

export interface RagQueryRequest {
  query: string;
  top_k: number;
  mode: SearchMode;
}

export interface Citation {
  chunk_id: string;
  source: string;
  section: string;
  score: number;
  lexical_rank: number | null;
  vector_rank: number | null;
  excerpt: string;
}

export interface RagQueryResponse {
  query: string;
  mode: SearchMode;
  provider: string;
  latency_ms: number;
  answer: string;
  grounded: boolean;
  injection_detected: boolean;
  citations: Citation[];
  query_plan_note: string;
}

export interface EvalCase {
  id: Id;
  query: string;
  category: string;
  expected_chunk_id: string;
  top_hit_id: string | null;
  mrr: number;
  passed: boolean;
}

export interface RagEvals {
  precision_at_3: number;
  mrr: number;
  citation_grounding_rate: number;
  injection_block_rate: number;
  total_cases: number;
  passed_cases: number;
  cases: EvalCase[];
}

export type DeliveryStatus = 'processed' | 'deduplicated' | 'dlq' | 'replayed' | (string & {});

export interface WebhookDelivery {
  id: Id;
  idempotency_key: string;
  event_type: string;
  source_system: string;
  payload: Record<string, unknown>;
  signature_valid: boolean;
  status: DeliveryStatus;
  attempt_count: number;
  last_error: string | null;
  created_at: string;
  replayed_at: string | null;
}

export interface WebhookSummary {
  total: number;
  processed: number;
  deduplicated: number;
  dlq: number;
  replayed: number;
}

export interface WebhookDeliveries {
  summary: WebhookSummary;
  deliveries: WebhookDelivery[];
}

export interface SignDemoRequest {
  event_type: string;
  idempotency_key: string;
  source_system: string;
  payload: Record<string, unknown>;
}

export interface SignDemoResponse {
  canonical_body: string;
  signature_header: string;
  secret_hint: string;
  headers: Record<string, string>;
}

export type IngestKind = 'processed' | 'deduplicated' | 'dlq' | 'rejected' | 'error';

export interface IngestOutcome {
  kind: IngestKind;
  status: number;
  body: Record<string, unknown> | null;
}

export type Platform = 'power-automate' | 'make' | 'n8n';

export interface Blueprint {
  platform: Platform;
  filename: string;
  description: string;
  setup_steps: string[];
  blueprint: unknown;
}
