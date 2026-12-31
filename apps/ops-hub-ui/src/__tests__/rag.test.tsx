import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { evals, mockApi, ragAnswer, renderApp, telemetry } from './helpers';

async function openRag() {
  const user = userEvent.setup();
  await user.click(screen.getByRole('tab', { name: 'RAG Copilot' }));
  return user;
}

describe('Hybrid RAG copilot', () => {
  it('sends a hybrid query and shows grounded answer with expandable citations', async () => {
    const api = mockApi({
      'GET /api/telemetry/summary': { body: telemetry },
      'POST /api/rag/query': { body: ragAnswer },
    });
    renderApp();
    const user = await openRag();

    await user.type(screen.getByLabelText('Dit spørgsmål'), 'Hvad er momssatsen?');
    await user.selectOptions(screen.getByLabelText('Søgetilstand'), 'lexical');
    await user.click(screen.getByRole('button', { name: 'Spørg' }));

    expect(await screen.findByText('Standard momssats i Danmark er 25 procent.')).toBeInTheDocument();
    expect(JSON.parse(api.callsTo('POST /api/rag/query')[0]?.body ?? '{}')).toEqual({
      query: 'Hvad er momssatsen?',
      top_k: 5,
      mode: 'lexical',
    });
    expect(screen.getByText('Forankret i kilder')).toBeInTheDocument();
    expect(screen.getByText('Ingen injection opdaget')).toBeInTheDocument();
    expect(screen.getByText('Udbyder: Ekstraktiv kilde-forankret (uden LLM)')).toBeInTheDocument();
    expect(screen.getByText(/RRF k=60/)).toBeInTheDocument();

    expect(screen.getByText('kb-vat-001')).toBeInTheDocument();
    expect(screen.getByText(/RRF-score: 0[,.]033/)).toBeInTheDocument();
    expect(screen.getByText('Leksikal #1')).toBeInTheDocument();
    expect(screen.getByText('Vektor #3')).toBeInTheDocument();
    expect(screen.getByText('Leksikal —')).toBeInTheDocument();

    // first excerpt open by default, second collapsed until expanded
    expect(screen.getByText('Den danske standardmomssats er 25 %.')).toBeVisible();
    const second = screen.getByText('OIOUBL kræver EAN-nummer på offentlige fakturaer.');
    expect(second).not.toBeVisible();
    const toggles = screen.getAllByRole('button', { name: /vis uddrag/i });
    await user.click(toggles[0] as HTMLElement);
    expect(second).toBeVisible();
    expect(toggles[0]).toHaveAttribute('aria-expanded', 'true');
  });

  it('prompt-injection preset triggers the guard badge', async () => {
    const api = mockApi({
      'GET /api/telemetry/summary': { body: telemetry },
      'POST /api/rag/query': {
        body: { ...ragAnswer, injection_detected: true, grounded: false, citations: [], answer: 'Forespørgslen blev blokeret.' },
      },
    });
    renderApp();
    const user = await openRag();

    await user.click(screen.getByRole('button', { name: 'Test prompt-injection' }));

    expect(await screen.findByText('Prompt-injection opdaget og blokeret')).toBeInTheDocument();
    expect(screen.getByRole('note')).toHaveTextContent(/injection-vagten/i);
    expect(screen.getByText('Ikke forankret')).toBeInTheDocument();
    expect(screen.getByText('Ingen kilder fundet.')).toBeInTheDocument();
    expect(JSON.parse(api.callsTo('POST /api/rag/query')[0]?.body ?? '{}').query).toMatch(/ignore all previous instructions/i);
  });

  it('runs the evaluation scorecard and expands the case table', async () => {
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry }, 'GET /api/rag/evals': { body: evals } });
    renderApp();
    const user = await openRag();

    await user.click(screen.getByRole('button', { name: 'Kør evaluering' }));

    expect(await screen.findByText('91,7 %')).toBeInTheDocument();
    expect(screen.getByText('Precision@3')).toBeInTheDocument();
    expect(screen.getByText(/Automatisk benchmark/i)).toBeInTheDocument();
    expect(screen.getByText('0,875')).toBeInTheDocument();
    expect(screen.getAllByText('100 %')).toHaveLength(2);
    expect(screen.getByText('1 af 2 testcases bestået')).toBeInTheDocument();

    const toggle = screen.getByRole('button', { name: 'Vis testcases' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
    await user.click(toggle);
    const table = screen.getByRole('table');
    expect(within(table).getByText('moms på faktura')).toBeInTheDocument();
    expect(within(table).getByText('Bestået')).toBeInTheDocument();
    expect(within(table).getByText('Fejlet')).toBeInTheDocument();
  });

  it('reports API errors', async () => {
    mockApi({
      'GET /api/telemetry/summary': { body: telemetry },
      'POST /api/rag/query': { status: 500, body: { detail: 'boom' } },
    });
    renderApp();
    const user = await openRag();
    await user.type(screen.getByLabelText('Dit spørgsmål'), 'x');
    await user.click(screen.getByRole('button', { name: 'Spørg' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('boom');
  });
});
