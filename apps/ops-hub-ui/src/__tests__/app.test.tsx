import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { mockApi, renderApp, telemetry } from './helpers';

describe('App shell, i18n and accessibility', () => {
  it('renders accessible landmarks, brand links and the synthetic-data banner in Danish', async () => {
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry } });
    renderApp();

    expect(screen.getByRole('banner')).toBeInTheDocument();
    expect(screen.getByRole('main')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /gå til hovedindhold/i })).toHaveAttribute('href', '#main');
    expect(screen.getByText('Interaktiv demo (fiktive data) — Calvin Smith Aalbaek')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /tilbage til smithaalbaek\.dk/i })).toHaveAttribute('href', 'https://smithaalbaek.dk');
    expect(screen.getByRole('link', { name: 'Faktura-auditor' })).toHaveAttribute('href', 'https://faktura.smithaalbaek.dk');
    expect(screen.getByRole('link', { name: 'Ordre-parser' })).toHaveAttribute('href', 'https://ordre.smithaalbaek.dk');
    expect(document.documentElement.lang).toBe('da');
    expect(await screen.findByTestId('service-faktura-auditor')).toBeInTheDocument();
  });

  it('toggles DA/EN, updates <html lang> and persists the choice', async () => {
    const user = userEvent.setup();
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry } });
    renderApp();

    expect(screen.getByRole('tab', { name: 'Telemetri' })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'English' }));

    expect(screen.getByRole('tab', { name: 'Telemetry' })).toBeInTheDocument();
    expect(screen.getByText('Interactive demo (synthetic data) — Calvin Smith Aalbaek')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'true');
    expect(document.documentElement.lang).toBe('en');
    expect(window.localStorage.getItem('ops-hub-lang')).toBe('en');

    await user.click(screen.getByRole('button', { name: 'Dansk' }));
    expect(screen.getByRole('tab', { name: 'Telemetri' })).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('da');
  });

  it('implements the ARIA tabs pattern with arrow/Home/End keyboard navigation', async () => {
    const user = userEvent.setup();
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry }, 'GET /api/webhooks/deliveries': { body: { summary: { total: 0, processed: 0, deduplicated: 0, dlq: 0, replayed: 0 }, deliveries: [] } } });
    renderApp();

    const tablist = screen.getByRole('tablist');
    const tabs = within(tablist).getAllByRole('tab');
    expect(tabs).toHaveLength(4);
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
    expect(tabs[1]).toHaveAttribute('tabindex', '-1');

    tabs[0]?.focus();
    await user.keyboard('{ArrowRight}');
    expect(tabs[1]).toHaveAttribute('aria-selected', 'true');
    expect(tabs[1]).toHaveFocus();
    expect(screen.getByRole('tabpanel', { name: 'RAG Copilot' })).toBeVisible();

    await user.keyboard('{End}');
    expect(tabs[3]).toHaveAttribute('aria-selected', 'true');
    await user.keyboard('{ArrowRight}');
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
    await user.keyboard('{ArrowLeft}');
    expect(tabs[3]).toHaveAttribute('aria-selected', 'true');
    await user.keyboard('{Home}');
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
  });
});
