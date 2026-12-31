import type {
  Blueprint,
  IngestKind,
  IngestOutcome,
  Id,
  Platform,
  RagEvals,
  RagQueryRequest,
  RagQueryResponse,
  SignDemoRequest,
  SignDemoResponse,
  TelemetrySummary,
  WebhookDeliveries,
} from '../types/api';

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function readJson(res: Response): Promise<unknown> {
  const text = await res.text();
  if (!text) return null;
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return text;
  }
}

function describeError(status: number, body: unknown): string {
  if (body && typeof body === 'object' && 'detail' in body) {
    const detail = (body as { detail: unknown }).detail;
    if (typeof detail === 'string') return detail;
  }
  return `HTTP ${status}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: { Accept: 'application/json', ...(init?.headers ?? {}) },
    });
  } catch (err) {
    throw new ApiError(0, err instanceof Error ? err.message : 'Network error');
  }
  const body = await readJson(res);
  if (!res.ok) throw new ApiError(res.status, describeError(res.status, body));
  return body as T;
}

function postJson<T>(path: string, payload: unknown): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
}

export const getTelemetrySummary = (): Promise<TelemetrySummary> =>
  request<TelemetrySummary>('/api/telemetry/summary');

export const queryRag = (req: RagQueryRequest): Promise<RagQueryResponse> =>
  postJson<RagQueryResponse>('/api/rag/query', req);

export const getRagEvals = (): Promise<RagEvals> => request<RagEvals>('/api/rag/evals');

export const getDeliveries = (): Promise<WebhookDeliveries> =>
  request<WebhookDeliveries>('/api/webhooks/deliveries');

export const signDemo = (req: SignDemoRequest): Promise<SignDemoResponse> =>
  postJson<SignDemoResponse>('/api/webhooks/sign-demo', req);

export const replayDelivery = (id: Id): Promise<unknown> =>
  request<unknown>(`/api/webhooks/deliveries/${encodeURIComponent(String(id))}/replay`, {
    method: 'POST',
  });

export const getBlueprint = (platform: Platform): Promise<Blueprint> =>
  request<Blueprint>(`/api/blueprints/${platform}`);

export const listBlueprints = (): Promise<unknown> => request<unknown>('/api/blueprints');

function kindForStatus(status: number): IngestKind {
  switch (status) {
    case 201:
      return 'processed';
    case 200:
      return 'deduplicated';
    case 202:
      return 'dlq';
    case 401:
      return 'rejected';
    default:
      return 'error';
  }
}

/**
 * Sends the raw canonical body byte-for-byte (the HMAC is computed over it).
 * Never throws on 200/201/202/401 — those are meaningful outcomes of the sandbox.
 */
export async function ingestWebhook(
  rawBody: string,
  headers: Record<string, string>,
): Promise<IngestOutcome> {
  let res: Response;
  try {
    res = await fetch('/api/webhooks/ingest', { method: 'POST', headers, body: rawBody });
  } catch (err) {
    throw new ApiError(0, err instanceof Error ? err.message : 'Network error');
  }
  const parsed = await readJson(res);
  const body = parsed && typeof parsed === 'object' ? (parsed as Record<string, unknown>) : null;
  return { kind: kindForStatus(res.status), status: res.status, body };
}
