import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { mockApi, renderApp, telemetry } from './helpers';

describe('Telemetry & PostgreSQL health', () => {
  it('renders service cards, database badges, KPIs and recent runs', async () => {
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry } });
    renderApp();

    const faktura = await screen.findByTestId('service-faktura-auditor');
    expect(within(faktura).getByText('Sund')).toBeInTheDocument();
    expect(within(faktura).getByText(/12[,.]5 ms/)).toBeInTheDocument();
    expect(within(screen.getByTestId('service-ordre-parser')).getByText('Forringet')).toBeInTheDocument();
    expect(within(screen.getByTestId('service-ops-hub-api')).getByText('Nede')).toBeInTheDocument();

    expect(screen.getByText('PostgreSQL 16.4')).toBeInTheDocument();
    expect(screen.getByText('pgvector aktiv')).toBeInTheDocument();
    expect(screen.getByText(/Alembic-revision: 0002_hybrid_rag/)).toBeInTheDocument();
    expect(screen.getByText('knowledge_chunks').nextSibling).toHaveTextContent('42');

    expect(screen.getByText('Forespørgsler i alt').nextSibling).toHaveTextContent('1.234');
    expect(screen.getByText('DLQ afventer').nextSibling).toHaveTextContent('2');

    const runs = screen.getByRole('table');
    expect(within(runs).getByText('invoice-audit')).toBeInTheDocument();
    expect(within(runs).getByText('Parser timeout')).toBeInTheDocument();
    expect(within(runs).getByText('Fejlet')).toBeInTheDocument();
  });

  it('re-fetches on Refresh and renders English labels', async () => {
    const user = userEvent.setup();
    const api = mockApi({ 'GET /api/telemetry/summary': { body: telemetry } });
    renderApp();
    await screen.findByTestId('service-faktura-auditor');
    await user.click(screen.getByRole('button', { name: 'English' }));
    expect(screen.getByText('pgvector enabled')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Refresh' }));
    await screen.findByText('Healthy');
    expect(api.callsTo('GET /api/telemetry/summary')).toHaveLength(2);
  });

  it('shows an alert when the API fails', async () => {
    mockApi({ 'GET /api/telemetry/summary': { status: 503, body: { detail: 'db unavailable' } } });
    renderApp();
    expect(await screen.findByRole('alert')).toHaveTextContent('db unavailable');
  });
});
