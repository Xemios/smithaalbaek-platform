import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { tamperBody } from '../components/WebhooksPanel';
import type { WebhookDelivery } from '../types/api';
import { delivery, deliveriesOf, mockApi, renderApp, signed, telemetry } from './helpers';
import type { MockReply } from './helpers';

async function openWebhooks() {
  const user = userEvent.setup();
  await user.click(screen.getByRole('tab', { name: 'Webhooks' }));
  return user;
}

function setup(ingestReply: MockReply | ((n: number) => MockReply), initial: WebhookDelivery[] = []) {
  let list = initial;
  let n = 0;
  const api = mockApi({
    'GET /api/telemetry/summary': { body: telemetry },
    'GET /api/webhooks/deliveries': () => ({ body: deliveriesOf(list) }),
    'POST /api/webhooks/sign-demo': { body: signed },
    'POST /api/webhooks/ingest': () => {
      n += 1;
      return typeof ingestReply === 'function' ? ingestReply(n) : ingestReply;
    },
    'POST /api/webhooks/deliveries/d-9/replay': () => {
      list = [delivery({ id: 'd-9', status: 'replayed', attempt_count: 2 })];
      return { body: { id: 'd-9', status: 'replayed' } };
    },
  });
  return { api, setList: (l: WebhookDelivery[]) => (list = l) };
}

describe('Webhook HMAC, idempotency and DLQ sandbox', () => {
  it('signs then ingests the raw canonical body with HMAC + idempotency headers (201)', async () => {
    const { api } = setup({ status: 201, body: { status: 'processed' } });
    renderApp();
    const user = await openWebhooks();

    const keyInput = screen.getByLabelText('X-Idempotency-Key');
    await user.clear(keyInput);
    await user.type(keyInput, 'my-key-1');
    await user.click(screen.getByRole('button', { name: 'Signér og send' }));

    expect(await screen.findByText(/201 Behandlet/)).toBeInTheDocument();
    const sign = JSON.parse(api.callsTo('POST /api/webhooks/sign-demo')[0]?.body ?? '{}');
    expect(sign).toMatchObject({ event_type: 'economic.invoice.audited', idempotency_key: 'my-key-1', source_system: 'e-conomic' });
    const ingest = api.callsTo('POST /api/webhooks/ingest')[0];
    expect(ingest?.body).toBe(signed.canonical_body);
    expect(ingest?.headers['x-hub-signature-256']).toBe('sha256=abc123');
    expect(ingest?.headers['x-idempotency-key']).toBe('my-key-1');
    expect(ingest?.headers['x-simulate-downstream-failure']).toBe('false');
    expect(ingest?.headers['content-type']).toBe('application/json');
  });

  it('tamper switch alters the body after signing and surfaces 401 rejection', async () => {
    const { api } = setup({ status: 401, body: { detail: 'invalid signature' } });
    renderApp();
    const user = await openWebhooks();

    await user.click(screen.getByRole('switch', { name: /manipulér body efter signering/i }));
    await user.click(screen.getByRole('button', { name: 'Signér og send' }));

    expect(await screen.findByText(/401 Afvist/)).toBeInTheDocument();
    expect(screen.getByText(/· manipuleret/)).toBeInTheDocument();
    const body = api.callsTo('POST /api/webhooks/ingest')[0]?.body;
    expect(body).not.toBe(signed.canonical_body);
    expect(body).toBe(tamperBody(signed.canonical_body));
    expect(() => JSON.parse(body ?? '')).not.toThrow();
  });

  it('simulate-failure switch sends the header and shows the 202 DLQ outcome', async () => {
    const { api } = setup({ status: 202, body: { status: 'dlq' } });
    renderApp();
    const user = await openWebhooks();

    await user.click(screen.getByRole('switch', { name: /simulér nedstrøms erp 503/i }));
    await user.click(screen.getByRole('button', { name: 'Signér og send' }));

    expect(await screen.findByText(/202 DLQ/)).toBeInTheDocument();
    expect(api.callsTo('POST /api/webhooks/ingest')[0]?.headers['x-simulate-downstream-failure']).toBe('true');
  });

  it('"Send duplicate key" reuses the last key and shows the 200 deduplicated outcome', async () => {
    const { api } = setup((n) => (n === 1 ? { status: 201, body: {} } : { status: 200, body: { status: 'deduplicated' } }));
    renderApp();
    const user = await openWebhooks();

    const dup = screen.getByRole('button', { name: 'Send duplikeret nøgle' });
    expect(dup).toBeDisabled();

    await user.click(screen.getByRole('button', { name: 'Signér og send' }));
    await screen.findByText(/201 Behandlet/);
    expect(dup).toBeEnabled();
    await user.click(dup);

    expect(await screen.findByText(/200 Dedupliceret/)).toBeInTheDocument();
    const keys = api.callsTo('POST /api/webhooks/ingest').map((c) => c.headers['x-idempotency-key']);
    expect(keys).toHaveLength(2);
    expect(keys[0]).toBe(keys[1]);
  });

  it('switching event preset changes the payload and rejects invalid JSON', async () => {
    setup({ status: 201, body: {} });
    renderApp();
    const user = await openWebhooks();

    await user.selectOptions(screen.getByLabelText('Hændelsestype'), 'shopify.order.created');
    expect((screen.getByLabelText('Payload (JSON)') as HTMLTextAreaElement).value).toContain('NB-1001');

    await user.clear(screen.getByLabelText('Payload (JSON)'));
    await user.type(screen.getByLabelText('Payload (JSON)'), 'not json');
    await user.click(screen.getByRole('button', { name: 'Signér og send' }));
    expect(await screen.findByText('Payload er ikke et gyldigt JSON-objekt.')).toBeInTheDocument();
  });

  it('lists deliveries with status + HMAC badges and replays DLQ rows', async () => {
    setup(
      { status: 201, body: {} },
      [
        delivery({ id: 'd-1', status: 'processed' }),
        delivery({ id: 'd-9', status: 'dlq', attempt_count: 3, last_error: 'ERP 503', signature_valid: true }),
        delivery({ id: 'd-3', status: 'processed', signature_valid: false }),
      ],
    );
    renderApp();
    const user = await openWebhooks();

    const table = await screen.findByRole('table');
    const rows = within(table).getAllByRole('row');
    expect(rows).toHaveLength(4);
    expect(within(table).getByText('ERP 503')).toBeInTheDocument();
    expect(within(table).getByText('HMAC ugyldig')).toBeInTheDocument();
    expect(within(table).getAllByText('HMAC gyldig')).toHaveLength(2);
    const replayButtons = within(table).getAllByRole('button', { name: /genafspil fra dlq/i });
    expect(replayButtons).toHaveLength(1);

    await user.click(replayButtons[0] as HTMLElement);

    expect(await screen.findByText('Levering d-9 genafspillet.')).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText('Genafspillet', { selector: 'span span' })).toBeInTheDocument());
    expect(screen.queryByRole('button', { name: /genafspil fra dlq/i })).not.toBeInTheDocument();
  });
});
