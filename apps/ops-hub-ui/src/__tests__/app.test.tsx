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
    expect(screen.getByRole('link', { name: 'OpenAPI' })).toHaveAttribute('href', '/api/docs');
    expect(screen.getByRole('link', { name: 'GitHub' })).toHaveAttribute('href', 'https://github.com/Xemios/smithaalbaek-platform');
    expect(document.documentElement.lang).toBe('da');
    expect(await screen.findByTestId('service-faktura-auditor')).toBeInTheDocument();
  });

  it('respects ?lang=en, ?lang=da, localStorage, and navigator.language priority', async () => {
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry } });

    // ?lang=en overrides saved DA and browser DA
    window.localStorage.setItem('ops-hub-lang', 'da');
    window.history.replaceState({}, '', '/?lang=en');
    const first = renderApp();
    expect(document.documentElement.lang).toBe('en');
    expect(screen.getByRole('tab', { name: 'Telemetry' })).toBeInTheDocument();
    expect(screen.getByText('Try in 30 seconds')).toBeInTheDocument();
    first.unmount();

    // ?lang=da overrides saved EN
    window.localStorage.setItem('ops-hub-lang', 'en');
    window.history.replaceState({}, '', '/?lang=da');
    const second = renderApp();
    expect(document.documentElement.lang).toBe('da');
    expect(screen.getByRole('tab', { name: 'Telemetri' })).toBeInTheDocument();
    second.unmount();

    // navigator.language starting with "en" defaults to EN when no query/storage set
    window.localStorage.clear();
    window.history.replaceState({}, '', '/');
    Object.defineProperty(window.navigator, 'language', { value: 'en-GB', configurable: true });
    const third = renderApp();
    expect(document.documentElement.lang).toBe('en');
    expect(screen.getByRole('tab', { name: 'Telemetry' })).toBeInTheDocument();
    third.unmount();
  });

  it('switches tabs via the "Prøv på 30 sek." guided action bar', async () => {
    const user = userEvent.setup();
    mockApi({
      'GET /api/telemetry/summary': { body: telemetry },
      'GET /api/webhooks/deliveries': { body: { summary: { total: 0, processed: 0, deduplicated: 0, dlq: 0, replayed: 0 }, deliveries: [] } },
      'GET /api/blueprints/power-automate': { body: { platform: 'power-automate', filename: 'pa.json', description: 'd', setup_steps: [], blueprint: {} } },
    });
    renderApp();

    const guide = screen.getByRole('region', { name: 'Prøv på 30 sek.' });
    await user.click(within(guide).getByRole('button', { name: 'Kør Hybrid RAG + Evals' }));
    expect(screen.getByRole('tab', { name: 'RAG Copilot' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel', { name: 'RAG Copilot' })).toBeVisible();

    await user.click(within(guide).getByRole('button', { name: 'Test HMAC Webhook + DLQ' }));
    expect(screen.getByRole('tab', { name: 'Webhooks' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel', { name: 'Webhooks' })).toBeVisible();

    await user.click(within(guide).getByRole('button', { name: 'Hent Power Automate / n8n' }));
    expect(screen.getByRole('tab', { name: 'Blueprints' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel', { name: 'Blueprints' })).toBeVisible();
  });

  it('toggles DA/EN, updates <html lang> and persists the choice', async () => {
    const user = userEvent.setup();
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry } });
    renderApp();

    expect(screen.getByRole('tab', { name: 'Telemetri' })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'English' }));

    expect(screen.getByRole('tab', { name: 'Telemetry' })).toBeInTheDocument();
    expect(screen.getByText('Interactive demo (synthetic data) — Calvin Smith Aalbaek')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Invoice auditor' })).toHaveAttribute('href', 'https://faktura.smithaalbaek.dk/?lang=en');
    expect(screen.getByRole('link', { name: 'Order parser' })).toHaveAttribute('href', 'https://ordre.smithaalbaek.dk/?lang=en');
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
