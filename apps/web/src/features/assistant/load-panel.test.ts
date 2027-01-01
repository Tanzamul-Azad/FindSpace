import { afterEach, describe, expect, it, vi } from 'vitest';
import { loadPanel, preparePanel } from './load-panel';

const text = vi.hoisted(() => ({ bn: vi.fn(), en: vi.fn() }));
vi.mock('./text', () => ({ loadText: text }));
vi.mock('./panel', () => ({ Panel: () => null }));

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetAllMocks();
});

describe('preparing the assistant while a renter types', () => {
  it.each([
    { onLine: false },
    { connection: { saveData: true } },
    { connection: { effectiveType: '3g' } },
    { hardwareConcurrency: 2 },
  ])('respects constrained sessions %o', (hints) => {
    vi.stubGlobal('navigator', hints);
    preparePanel('bn');
    expect(text.bn).not.toHaveBeenCalled();
    expect(text.en).not.toHaveBeenCalled();
  });

  it('loads just the selected language, with a fresh attempt after a failed warmup', async () => {
    vi.stubGlobal('navigator', { onLine: true });
    text.bn.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce('ready');
    preparePanel('bn');
    expect(text.bn).toHaveBeenCalledTimes(1);
    expect((await loadPanel('bn'))[1]).toBe('ready');
    expect(text.en).not.toHaveBeenCalled();
  });
});
