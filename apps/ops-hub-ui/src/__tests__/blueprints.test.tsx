import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { blueprints, mockApi, renderApp, telemetry } from './helpers';

async function openBlueprints() {
  const user = userEvent.setup();
  await user.click(screen.getByRole('tab', { name: 'Blueprints' }));
  return user;
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe('Automation blueprints viewer', () => {
  const routes = () => ({
    'GET /api/telemetry/summary': { body: telemetry },
    'GET /api/blueprints/power-automate': { body: blueprints['power-automate'] },
    'GET /api/blueprints/make': { body: blueprints.make },
    'GET /api/blueprints/n8n': { body: blueprints.n8n },
  });

  it('shows Power Automate by default, setup steps and switches platform (cached)', async () => {
    const api = mockApi(routes());
    renderApp();
    const user = await openBlueprints();

    const panel = screen.getByRole('tabpanel', { name: 'Blueprints' });
    expect(await within(panel).findByText('Open Power Automate')).toBeInTheDocument();
    expect(within(panel).getByRole('button', { name: /power automate/i })).toHaveAttribute('aria-pressed', 'true');
    expect(within(panel).getByLabelText('Blueprint JSON')).toHaveTextContent('"triggers"');

    await user.click(within(panel).getByRole('button', { name: /make\.com/i }));
    expect(await within(panel).findByText('Create a scenario')).toBeInTheDocument();
    expect(within(panel).getByLabelText('Blueprint JSON')).toHaveTextContent('Hub scenario');

    await user.click(within(panel).getByRole('button', { name: /n8n/i }));
    expect(await within(panel).findByText('Import from file')).toBeInTheDocument();

    await user.click(within(panel).getByRole('button', { name: /make\.com/i }));
    expect(within(panel).getByText('Create a scenario')).toBeInTheDocument();
    expect(api.callsTo('GET /api/blueprints/make')).toHaveLength(1);
  });

  it('copies the blueprint JSON to the clipboard', async () => {
    mockApi(routes());
    renderApp();
    const user = await openBlueprints();
    await screen.findByText('Open Power Automate');

    await user.click(screen.getByRole('button', { name: 'Kopiér' }));

    expect(await screen.findByText('Kopieret til udklipsholder')).toBeInTheDocument();
    expect(await navigator.clipboard.readText()).toBe(JSON.stringify(blueprints['power-automate']?.blueprint, null, 2));
  });

  it('downloads the blueprint as a .json file', async () => {
    mockApi(routes());
    const createUrl = vi.fn(() => 'blob:mock');
    const revoke = vi.fn();
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: createUrl, revokeObjectURL: revoke }));
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined);
    renderApp();
    const user = await openBlueprints();
    await screen.findByText('Open Power Automate');

    await user.click(screen.getByRole('button', { name: 'Download .json' }));

    expect(createUrl).toHaveBeenCalledOnce();
    expect(click).toHaveBeenCalledOnce();
    expect(revoke).toHaveBeenCalledWith('blob:mock');
    expect(await screen.findByText('Download startet')).toBeInTheDocument();
  });

  it('shows an error when the blueprint cannot be loaded', async () => {
    mockApi({ 'GET /api/telemetry/summary': { body: telemetry } });
    renderApp();
    await openBlueprints();
    expect(await screen.findByRole('alert')).toHaveTextContent('not found');
  });
});
