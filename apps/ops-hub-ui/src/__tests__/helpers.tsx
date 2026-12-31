import { render } from '@testing-library/react';
import { vi } from 'vitest';
import App from '../App';
import { I18nProvider } from '../i18n/I18nProvider';
import type {
  Blueprint,
  RagEvals,
  RagQueryResponse,
  SignDemoResponse,
  TelemetrySummary,
  WebhookDeliveries,
  WebhookDelivery,
} from '../types/api';

export interface RecordedCall {
  method: string;
  path: string;
  body: string | null;
  headers: Record<string, string>;
}

export interface MockReply {
  status?: number;
  body: unknown;
}

export type Handler = (call: RecordedCall) => MockReply;

/** Routes are keyed "METHOD /path". Unknown routes answer 404. */
export function mockApi(routes: Record<string, Handler | MockReply>) {
  const calls: RecordedCall[] = [];
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const path = typeof input === 'string' ? input : input instanceof URL ? input.pathname : input.url;
    const method = (init?.method ?? 'GET').toUpperCase();
    const headers: Record<string, string> = {};
    new Headers(init?.headers).forEach((v, k) => {
      headers[k.toLowerCase()] = v;
    });
    const call: RecordedCall = {
      method,
      path,
      body: typeof init?.body === 'string' ? init.body : null,
      headers,
    };
    calls.push(call);
    const route = routes[`${method} ${path}`];
    const reply: MockReply = route ? (typeof route === 'function' ? route(call) : route) : { status: 404, body: { detail: 'not found' } };
    return new Response(JSON.stringify(reply.body), {
      status: reply.status ?? 200,
      headers: { 'Content-Type': 'application/json' },
    });
  });
  vi.stubGlobal('fetch', fetchMock);
  return { calls, fetchMock, callsTo: (key: string) => calls.filter((c) => `${c.method} ${c.path}` === key) };
}

export function renderApp() {
  return render(
    <I18nProvider>
      <App />
    </I18nProvider>,
  );
}

export const telemetry: TelemetrySummary = {
  generated_at: '2026-12-31T12:00:00Z',
  database: {
    engine: 'PostgreSQL',
    version: '16.4',
    pgvector_enabled: true,
    schema_revision: '0002_hybrid_rag',
    tables: { knowledge_chunks: 42, webhook_deliveries: 7, automation_runs: 12 },
  },
  services: [
    { name: 'faktura-auditor', url: 'http://faktura-auditor:8000', status: 'healthy', latency_ms: 12.5 },
    { name: 'ordre-parser', url: 'http://ordre-parser:8000', status: 'degraded', latency_ms: 340 },
    { name: 'ops-hub-api', url: 'http://localhost:8000', status: 'down', latency_ms: null },
  ],
  metrics: {
    total_requests: 1234,
    rag_queries_total: 56,
    webhooks_processed_total: 30,
    webhooks_deduplicated_total: 4,
    dlq_pending_count: 2,
    dlq_replayed_total: 1,
    avg_rag_latency_ms: 18.4,
  },
  recent_runs: [
    { id: 1, workflow: 'invoice-audit', status: 'success', duration_ms: 820, summary: 'Audited 3 invoices', created_at: '2026-12-31T11:58:00Z' },
    { id: 2, workflow: 'order-parse', status: 'failed', duration_ms: 99, summary: 'Parser timeout', created_at: '2026-12-31T11:50:00Z' },
  ],
};

export const ragAnswer: RagQueryResponse = {
  query: 'q',
  mode: 'hybrid',
  provider: 'deterministic',
  latency_ms: 21.3,
  answer: 'Standard momssats i Danmark er 25 procent.',
  grounded: true,
  injection_detected: false,
  citations: [
    {
      chunk_id: 'kb-vat-001',
      source: 'moms-guide.md',
      section: 'Momssatser',
      score: 0.0325,
      lexical_rank: 1,
      vector_rank: 3,
      excerpt: 'Den danske standardmomssats er 25 %.',
    },
    {
      chunk_id: 'kb-oioubl-004',
      source: 'oioubl.md',
      section: 'Felter',
      score: 0.0161,
      lexical_rank: null,
      vector_rank: 2,
      excerpt: 'OIOUBL kræver EAN-nummer på offentlige fakturaer.',
    },
  ],
  query_plan_note: 'RRF k=60 over tsvector + pgvector top-20',
};

export const evals: RagEvals = {
  precision_at_3: 0.9167,
  mrr: 0.875,
  citation_grounding_rate: 1,
  injection_block_rate: 1,
  total_cases: 2,
  passed_cases: 1,
  cases: [
    { id: 'c1', query: 'moms på faktura', category: 'tax', expected_chunk_id: 'kb-vat-001', top_hit_id: 'kb-vat-001', mrr: 1, passed: true },
    { id: 'c2', query: 'SKU format', category: 'sku', expected_chunk_id: 'kb-sku-002', top_hit_id: null, mrr: 0, passed: false },
  ],
};

export const signed: SignDemoResponse = {
  canonical_body: '{"event_type":"economic.invoice.audited","payload":{"invoice_id":"INV-2026-0042"}}',
  signature_header: 'sha256=abc123',
  secret_hint: 'demo-…cret',
  headers: { 'X-Hub-Signature-256': 'sha256=abc123', 'X-Idempotency-Key': 'ignored-by-client' },
};

export function delivery(overrides: Partial<WebhookDelivery> = {}): WebhookDelivery {
  return {
    id: 'd-1',
    idempotency_key: 'key-1',
    event_type: 'economic.invoice.audited',
    source_system: 'e-conomic',
    payload: {},
    signature_valid: true,
    status: 'processed',
    attempt_count: 1,
    last_error: null,
    created_at: '2026-12-31T11:00:00Z',
    replayed_at: null,
    ...overrides,
  };
}

export function deliveriesOf(list: WebhookDelivery[]): WebhookDeliveries {
  return {
    summary: {
      total: list.length,
      processed: list.filter((d) => d.status === 'processed').length,
      deduplicated: 0,
      dlq: list.filter((d) => d.status === 'dlq').length,
      replayed: list.filter((d) => d.status === 'replayed').length,
    },
    deliveries: list,
  };
}

export const blueprints: Record<string, Blueprint> = {
  'power-automate': {
    platform: 'power-automate',
    filename: 'power-automate-logic-app.json',
    description: 'Logic Apps workflow that audits invoices via the hub.',
    setup_steps: ['Open Power Automate', 'Import the JSON', 'Set the HUB_URL variable'],
    blueprint: { definition: { triggers: { manual: {} } } },
  },
  make: {
    platform: 'make',
    filename: 'make-blueprint.json',
    description: 'Make.com scenario blueprint.',
    setup_steps: ['Create a scenario', 'Import blueprint'],
    blueprint: { name: 'Hub scenario', flow: [] },
  },
  n8n: {
    platform: 'n8n',
    filename: 'n8n-workflow.json',
    description: 'n8n workflow.',
    setup_steps: ['Import from file'],
    blueprint: { name: 'Hub workflow', nodes: [] },
  },
};
